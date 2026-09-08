"""Screen-pixel geometry; independent of UNO and of a monitor's origin."""

import math


def intersect_rects(first, second):
    """Intersect (x, y, width, height) rectangles, or return None."""
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[0] + first[2], second[0] + second[2])
    bottom = min(first[1] + first[3], second[1] + second[3])
    if right <= left or bottom <= top:
        return None
    return (left, top, right - left, bottom - top)


def selection_anchor(start, end, prefer_end=True):
    """Use a line's visual bounds, or the active end of a wrapped selection.

    Bounds are already in screen pixels (including zoom/DPI). The visual
    union handles RTL text and different font sizes on the same baseline.
    """
    overlap = min(start[1] + start[3], end[1] + end[3]) - max(start[1], end[1])
    same_line = overlap > 0 and overlap >= min(start[3], end[3]) * 0.5
    if same_line:
        left, top = min(start[0], end[0]), min(start[1], end[1])
        right = max(start[0] + start[2], end[0] + end[2])
        bottom = max(start[1] + start[3], end[1] + end[3])
        return (left, top, right - left, bottom - top)
    return end if prefer_end else start


def writer_view_anchor(view_data, edit_rect, line_height=20):
    """Map Writer's layout cursor to its actual editing window in screen pixels.

    SwView::WriteUserData stores cursor X/Y, zoom, viewport left/top/right/
    bottom, zoom type and object-selection flag, separated by semicolons.
    Cursor and viewport coordinates use the same layout units (twips).
    Their ratio to the editing window already includes zoom and display DPI.
    """
    if not isinstance(view_data, str):
        return None
    try:
        fields = view_data.split(";")
        if len(fields) != 9:
            return None
        values = tuple(float(value) for value in fields)
        edit_x, edit_y, edit_width, edit_height = map(float, edit_rect)
        line_height = float(line_height)
        if not all(math.isfinite(value) for value in (
                *values, edit_x, edit_y, edit_width, edit_height, line_height)):
            return None
        cursor_x, cursor_y, zoom, left, top, right, bottom, _, _ = values
        if (zoom <= 0 or right <= left or bottom <= top
                or edit_width <= 0 or edit_height <= 0 or line_height <= 0):
            return None
        # A cursor outside the visible editing surface is not a usable anchor.
        if not (left <= cursor_x < right and top <= cursor_y < bottom):
            return None
        x = edit_x + (cursor_x - left) * edit_width / (right - left)
        y = edit_y + (cursor_y - top) * edit_height / (bottom - top)
        if not math.isfinite(x) or not math.isfinite(y):
            return None
        return (int(round(x)), int(round(y)), 1, max(1, int(round(line_height))))
    except (TypeError, ValueError, OverflowError):
        return None


def clamp_position(target, rect, width, height, margin=4, anchor=None, gap=6):
    """Contain the toolbar, preferring above a selection and then below it."""
    x0, y0 = int(rect[0]) + margin, int(rect[1]) + margin
    x1 = max(x0, int(rect[0] + rect[2]) - margin - width)
    y1 = max(y0, int(rect[1] + rect[3]) - margin - height)
    x, y = target
    if anchor is not None:
        above = int(anchor[1]) - gap - height
        y = above if above >= y0 else int(anchor[1] + anchor[3]) + gap
    return (max(x0, min(int(x), x1)), max(y0, min(int(y), y1)))
