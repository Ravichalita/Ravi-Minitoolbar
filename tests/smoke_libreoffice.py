"""Isolated real-UNO smoke test. Never connects to the user's office profile.

Run with LibreOffice/program/python.exe tests/smoke_libreoffice.py.
No extension installation or interaction with the user's documents is needed.
"""
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
import uno
import pythonloader
service = pythonloader.Loader(uno.getComponentContext()).getModuleFromUrl(
    (ROOT / 'mini_toolbar_extension/pythonpath/MiniToolbarService.py').as_uri())


def main():
    temp_root = Path(tempfile.gettempdir()).resolve()
    profile = Path(tempfile.mkdtemp(prefix='minitoolbar-test-', dir=temp_root)).resolve()
    assert profile.is_relative_to(temp_root) and profile != temp_root
    pipe = 'minitoolbar_' + uuid.uuid4().hex
    office = Path(sys.executable).parent / 'soffice.com'
    process = subprocess.Popen([
        str(office), '-env:UserInstallation=' + profile.as_uri(), '--headless',
        '--nologo', '--nodefault', '--norestore', '--nofirststartwizard',
        '--accept=pipe,name=' + pipe + ';urp;StarOffice.ComponentContext',
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    desktop = None
    docs = []
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        deadline = time.monotonic() + 25
        while True:
            try:
                ctx = resolver.resolve('uno:pipe,name=' + pipe + ';urp;StarOffice.ComponentContext')
                break
            except Exception:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.1)
        desktop = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
        for _ in range(2):
            docs.append(desktop.loadComponentFromURL('private:factory/swriter', '_blank', 0, ()))
        doc = docs[-1]
        doc.Text.String = 'Alpha Beta Gamma\nSecond paragraph'
        ctrl = doc.CurrentController
        cursor = doc.Text.createTextCursor()
        cursor.gotoStart(False)
        cursor.goRight(5, True)
        ctrl.select(cursor)
        bar = service.MiniToolbarExtension(ctx)
        bar._cfg.update(enabled=True, language='pt', theme='dark')
        assert bar._get_text_selection(ctrl)[1], 'Real UNO selection was missed'
        bar._register()
        assert len(bar.active_docs) == 2, f'Registration: {len(bar.active_docs)}'
        bar._register()
        assert len(bar.active_docs) == 2, 'Duplicate listeners'
        bar._unregister()
        assert not bar.active_docs
        print('PASS: selection ranges and multi-document registration', flush=True)

        bar.last_frame = ctrl.getFrame()
        bar._ensure_dialog()
        bar._show_toolbar(ctrl)
        assert bar.dialog.isVisible(), 'Toolbar could not be shown'
        bar._refresh_toolbar_state(ctrl)
        size = bar.dialog.getControl('SizeCombo')
        size.setText('10,5')
        assert bar._on_size_changed(), 'Font size failed'
        assert abs(cursor.CharHeight - 10.5) < .01
        font = bar.dialog.getControl('FontCombo')
        font.setText('Liberation Serif')
        assert bar._on_font_changed(), 'Font change failed'
        assert cursor.CharFontName == 'Liberation Serif'
        bar.color_mode = 'highlight'
        bar._apply_color(0xFFFF00)
        assert cursor.CharBackColor == 0xFFFF00 and not cursor.CharBackTransparent
        bar._apply_color(-1)
        assert cursor.CharBackTransparent
        bar.color_mode = 'font'
        bar._apply_color(-1)
        assert cursor.CharColor == -1
        bar._ensure_color_popup()
        assert bar.color_popup.getControl('ResetColor') is not None
        bar._ensure_align_popup()
        assert len(bar._image_button_names) == 12, 'SVG controls fell back to text'
        for name in bar._image_button_names:
            model = bar.dialog.getControl(name).getModel()
            assert model.Graphic is not None, name
            assert model.Tabstop and model.HelpText, name
        graphic = bar._button_graphic('Bold')
        assert graphic == bar._button_graphic('Bold'), 'Artwork cache was bypassed'
        assert bar.color_popup.getControl('c0').getModel().Graphic is not None
        assert bar.align_popup.getControl('Ctr').getModel().Graphic is not None
        bar._hide()
        print('PASS: dialog, font/size, highlight removal, automatic color and popups', flush=True)

        first = doc.Text.createTextCursor()
        first.gotoStart(False)
        first.goRight(1, True)
        first.CharHeight = 18
        ctrl.select(cursor)
        bar._refresh_toolbar_state(ctrl)
        assert bar.dialog.getControl('SizeCombo').getText() == '', 'Mixed size was not blank'
        print('PASS: mixed-selection state', flush=True)
        # Real callback service calls Python on the office queue.
        received = []
        bar._flush_selection_update = lambda: received.append(True)
        callback = ctx.ServiceManager.createInstanceWithContext('com.sun.star.awt.AsyncCallback', ctx)
        callback.addCallback(bar._selection_callback, None)
        deadline = time.monotonic() + 3
        while not received and time.monotonic() < deadline:
            time.sleep(.01)
        assert received, 'AsyncCallback was not delivered'
        print('PASS: UNO asynchronous callback', flush=True)
        bar._destroy_dialog()
        assert not bar._lsnr and bar.dialog is None
        for theme in ('light', 'dark'):
            for large in (False, True):
                bar._cfg.update(theme=theme, large=large)
                bar._ensure_dialog()
                assert len(bar._image_button_names) == 12, (theme, large)
                model = bar.dialog.getModel()
                for name in ('FontCombo', 'SizeCombo', *bar._image_button_names):
                    item = bar.dialog.getControl(name).getModel()
                    assert item.PositionX >= 0 and item.PositionX + item.Width <= model.Width, name
                    assert item.PositionY >= 0 and item.PositionY + item.Height <= model.Height, name
                bar._destroy_dialog()
        print('PASS: SVG rendering/cache, keyboard targets and both themes/sizes without clipping', flush=True)

        doc.Text.String = ('abcdefghij ' * 100 + '\n') * 1000
        cursor = doc.Text.createTextCursor()
        cursor.gotoEnd(True)
        ctrl.select(cursor)
        selection = ctrl.getSelection().getByIndex(0)
        def median_ms(fn):
            samples = []
            for _ in range(9):
                start = time.perf_counter()
                fn()
                samples.append((time.perf_counter() - start) * 1000)
            return round(statistics.median(samples), 3)
        metrics = {'selected_characters': 1101000,
                   'copy_and_strip_ms': median_ms(lambda: selection.getString().strip()),
                   'selection_presence_ms': median_ms(lambda: bar._get_text_selection(ctrl))}
        print('BENCHMARK (remote UNO, not end-to-end UI): ' + json.dumps(metrics), flush=True)
    finally:
        for doc in docs:
            try:
                doc.close(True)
            except Exception:
                pass
        if desktop:
            try:
                desktop.terminate()
            except Exception:
                pass
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)
        # Only the unique, validated test profile is removed.
        assert profile.is_relative_to(temp_root) and profile.name.startswith('minitoolbar-test-')
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == '__main__':
    main()
