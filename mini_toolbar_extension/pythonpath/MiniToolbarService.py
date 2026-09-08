# pyrefly: ignore [missing-import]
import uno
import unohelper
import os
import sys
import json
import traceback
import time
import math
import importlib.util
from datetime import datetime

# The UNO loader executes this file without adding its directory to sys.path.
# Load our sibling explicitly, also avoiding stale helpers from another OXT
# version in LibreOffice's shared sys.modules cache.
_geometry_spec = importlib.util.spec_from_file_location(
    "_ravic_minitoolbar_geometry", os.path.join(os.path.dirname(__file__), "MiniToolbarGeometry.py"))
_geometry = importlib.util.module_from_spec(_geometry_spec)
_geometry_spec.loader.exec_module(_geometry)
clamp_position = _geometry.clamp_position
intersect_rects = _geometry.intersect_rects
selection_anchor = _geometry.selection_anchor
writer_view_anchor = _geometry.writer_view_anchor
_visuals_spec = importlib.util.spec_from_file_location(
    "_ravic_minitoolbar_visuals", os.path.join(os.path.dirname(__file__), "MiniToolbarVisuals.py"))
_visuals = importlib.util.module_from_spec(_visuals_spec)
_visuals_spec.loader.exec_module(_visuals)
from com.sun.star.task import XJobExecutor, XJob
from com.sun.star.lang import XServiceInfo
from com.sun.star.view import XSelectionChangeListener
from com.sun.star.frame import XDispatchProvider, XDispatch, FeatureStateEvent
from com.sun.star.awt import (
    XMouseListener, XMouseMotionListener, XActionListener, XItemListener,
    XKeyListener, XFocusListener, XCallback, XMouseClickHandler, XKeyHandler, XWindowListener, Point, Size,
)

IMPLEMENTATION_NAME = "org.ravic.minitoolbar.MiniToolbarExtension"
SERVICE_NAMES = ("com.sun.star.task.JobExecutor", "com.sun.star.task.Job", "com.sun.star.frame.ProtocolHandler")
LOG_FILE = ""
CONFIG_FILE = ""
DEBUG_LOGGING = os.environ.get("MINITOOLBAR_DEBUG", "").lower() in ("1", "true", "yes")
CONFIG_CACHE_SECONDS = 5.0


def set_paths(ctx):
    global LOG_FILE, CONFIG_FILE
    if LOG_FILE: return
    try:
        ps = ctx.ServiceManager.createInstanceWithContext("com.sun.star.util.PathSubstitution", ctx)
        user_url = ps.substituteVariables("$(user)", True)
        user_path = uno.fileUrlToSystemPath(user_url)
    except:
        user_path = os.path.expanduser("~")
    LOG_FILE = os.path.join(user_path, "minitoolbar.log")
    CONFIG_FILE = os.path.join(user_path, "minitoolbar_config.json")

RECENT_MOUSE_SECONDS = 3.0
MM_100TH = 0
SYSTEM_WIN32 = 1
MAX_ACCESSIBLE_SEARCH = 60
TOOLBAR_GAP = 6
UI_CLAMP_MARGIN = 4
DRAG_THRESHOLD = 3

_ACTIVE_INSTANCE = None

# Normal layout
N_BTN = 14
N_FONT = 8
N_COMBO_W = 52
N_COMBO_H = 14
N_Y = 4
N_WIDTH = 279
N_HEIGHT = 22
N_SCR_W = 614
N_SCR_H = 48

# Large layout
L_BTN = 18
L_FONT = 9
L_COMBO_W = 68
L_COMBO_H = 18
L_Y = 5
L_WIDTH = 349
L_HEIGHT = 28
L_SCR_W = 768
L_SCR_H = 62

COLOR_PALETTE = [
    0x000000, 0x434343, 0x888888, 0xCCCCCC, 0xFFFFFF, 0xFF0000,
    0xFF9900, 0xFFFF00, 0x00CC00, 0x00CCFF, 0x0066FF, 0x9933FF,
    0xCC0000, 0x996600, 0x009900, 0x006666, 0x003399, 0x660099,
    0xFF9999, 0xFFCC99, 0xFFFF99, 0x99FF99, 0x99CCFF, 0xCC99FF,
]
CPOP_COLS = 6

COMMON_FONTS = [
    "Arial", "Arial Black", "Calibri", "Cambria", "Comic Sans MS",
    "Consolas", "Courier New", "Georgia", "Impact", "Lucida Sans",
    "Palatino Linotype", "Segoe UI", "Tahoma", "Times New Roman",
    "Trebuchet MS", "Verdana",
]

COMMON_SIZES = [
    "6", "7", "8", "9", "10", "10.5", "11", "12", "13", "14", "15",
    "16", "18", "20", "22", "24", "26", "28", "32", "36", "40", "44",
    "48", "54", "60", "66", "72", "80", "96",
]

THEMES = {
    "dark": {
        "toolbar_bg": 0x20242B,
        "button_bg": 0x20242B,
        "button_text": 0xE7ECF2,
        "input_bg": 0x2B313A,
        "input_text": 0xE7ECF2,
        "active_bg": 0x244C41,
        "active_text": 0xA7F3CF,
        "hover_bg": 0x343D49,
        "border": 0x45515F,
        "focus": 0x80DDB4,
        "dark_color_bg": 0xE0E0E0,
        "light_color_bg": 0x1F1F1F,
    },
    "light": {
        "toolbar_bg": 0xFAFBFC,
        "button_bg": 0xFAFBFC,
        "button_text": 0x344153,
        "input_bg": 0xEEF1F5,
        "input_text": 0x263244,
        "active_bg": 0xDCF3E8,
        "active_text": 0x176344,
        "hover_bg": 0xE7EDF3,
        "border": 0xCCD5DF,
        "focus": 0x25805D,
        "dark_color_bg": 0xF0F2F4,
        "light_color_bg": 0x202124,
    },
}

TRANSLATIONS = {
    "en": {
        "font_name": "Font family",
        "font_size": "Font size",
        "font_decrease": "Decrease font size",
        "font_increase": "Increase font size",
        "bold": "Bold",
        "italic": "Italic",
        "underline": "Underline",
        "strikeout": "Strikethrough",
        "superscript": "Superscript",
        "subscript": "Subscript",
        "alignment": "Paragraph alignment",
        "font_color": "Font color",
        "highlight_color": "Highlight color",
        "clear_formatting": "Clear formatting",
        "align_left": "Align left",
        "align_center": "Center",
        "align_right": "Align right",
        "align_justify": "Justify",
    },
    "pt": {
        "font_name": "Nome da fonte",
        "font_size": "Tamanho da fonte",
        "font_decrease": "Diminuir tamanho da fonte",
        "font_increase": "Aumentar tamanho da fonte",
        "bold": "Negrito",
        "italic": "Itálico",
        "underline": "Sublinhado",
        "strikeout": "Tachado",
        "superscript": "Sobrescrito",
        "subscript": "Subscrito",
        "alignment": "Alinhamento do parágrafo",
        "font_color": "Cor da fonte",
        "highlight_color": "Cor do realce",
        "clear_formatting": "Limpar formatação",
        "align_left": "Alinhar à esquerda",
        "align_center": "Centralizar",
        "align_right": "Alinhar à direita",
        "align_justify": "Justificar",
    },
    "es": {
        "font_name": "Nombre de la fuente",
        "font_size": "Tamaño de fuente",
        "font_decrease": "Reducir tamaño de fuente",
        "font_increase": "Aumentar tamaño de fuente",
        "bold": "Negrita",
        "italic": "Cursiva",
        "underline": "Subrayado",
        "strikeout": "Tachado",
        "superscript": "Superíndice",
        "subscript": "Subíndice",
        "alignment": "Alineación del párrafo",
        "font_color": "Color de fuente",
        "highlight_color": "Color de resaltado",
        "clear_formatting": "Borrar formato",
        "align_left": "Alinear a la izquierda",
        "align_center": "Centrar",
        "align_right": "Alinear a la derecha",
        "align_justify": "Justificar",
    },
    "de": {
        "font_name": "Schriftart",
        "font_size": "Schriftgröße",
        "font_decrease": "Schrift verkleinern",
        "font_increase": "Schrift vergrößern",
        "bold": "Fett",
        "italic": "Kursiv",
        "underline": "Unterstrichen",
        "strikeout": "Durchgestrichen",
        "superscript": "Hochgestellt",
        "subscript": "Tiefgestellt",
        "alignment": "Absatzausrichtung",
        "font_color": "Schriftfarbe",
        "highlight_color": "Hervorhebungsfarbe",
        "clear_formatting": "Formatierung löschen",
        "align_left": "Linksbündig",
        "align_center": "Zentriert",
        "align_right": "Rechtsbündig",
        "align_justify": "Blocksatz",
    },
    "fr": {
        "font_name": "Police",
        "font_size": "Taille de police",
        "font_decrease": "Réduire la taille de la police",
        "font_increase": "Augmenter la taille de la police",
        "bold": "Gras",
        "italic": "Italique",
        "underline": "Souligné",
        "strikeout": "Barré",
        "superscript": "Exposant",
        "subscript": "Indice",
        "alignment": "Alignement du paragraphe",
        "font_color": "Couleur de police",
        "highlight_color": "Couleur de surlignage",
        "clear_formatting": "Effacer le formatage",
        "align_left": "Aligner à gauche",
        "align_center": "Centrer",
        "align_right": "Aligner à droite",
        "align_justify": "Justifier",
    },
    "it": {
        "font_name": "Tipo di carattere",
        "font_size": "Dimensione carattere",
        "font_decrease": "Riduci dimensione carattere",
        "font_increase": "Aumenta dimensione carattere",
        "bold": "Grassetto",
        "italic": "Corsivo",
        "underline": "Sottolineato",
        "strikeout": "Barrato",
        "superscript": "Apice",
        "subscript": "Pedice",
        "alignment": "Allineamento paragrafo",
        "font_color": "Colore carattere",
        "highlight_color": "Colore evidenziazione",
        "clear_formatting": "Cancella formattazione",
        "align_left": "Allinea a sinistra",
        "align_center": "Centra",
        "align_right": "Allinea a destra",
        "align_justify": "Giustifica",
    },
    "pl": {
        "font_name": "Krój pisma",
        "font_size": "Rozmiar czcionki",
        "font_decrease": "Zmniejsz rozmiar czcionki",
        "font_increase": "Zwiększ rozmiar czcionki",
        "bold": "Pogrubienie",
        "italic": "Kursywa",
        "underline": "Podkreślenie",
        "strikeout": "Przekreślenie",
        "superscript": "Indeks górny",
        "subscript": "Indeks dolny",
        "alignment": "Wyrównanie akapitu",
        "font_color": "Kolor czcionki",
        "highlight_color": "Kolor wyróżnienia",
        "clear_formatting": "Wyczyść formatowanie",
        "align_left": "Wyrównaj do lewej",
        "align_center": "Wyśrodkuj",
        "align_right": "Wyrównaj do prawej",
        "align_justify": "Wyjustuj",
    },
    "nl": {
        "font_name": "Lettertype",
        "font_size": "Tekengrootte",
        "font_decrease": "Tekengrootte verkleinen",
        "font_increase": "Tekengrootte vergroten",
        "bold": "Vet",
        "italic": "Cursief",
        "underline": "Onderstrepen",
        "strikeout": "Doorhalen",
        "superscript": "Superscript",
        "subscript": "Subscript",
        "alignment": "Alinea-uitlijning",
        "font_color": "Tekstkleur",
        "highlight_color": "Markeringskleur",
        "clear_formatting": "Opmaak wissen",
        "align_left": "Links uitlijnen",
        "align_center": "Centreren",
        "align_right": "Rechts uitlijnen",
        "align_justify": "Uitvullen",
    },
    "ru": {
        "font_name": "Шрифт",
        "font_size": "Размер шрифта",
        "font_decrease": "Уменьшить размер шрифта",
        "font_increase": "Увеличить размер шрифта",
        "bold": "Полужирный",
        "italic": "Курсив",
        "underline": "Подчёркивание",
        "strikeout": "Зачёркивание",
        "superscript": "Надстрочный",
        "subscript": "Подстрочный",
        "alignment": "Выравнивание абзаца",
        "font_color": "Цвет шрифта",
        "highlight_color": "Цвет выделения",
        "clear_formatting": "Очистить форматирование",
        "align_left": "По левому краю",
        "align_center": "По центру",
        "align_right": "По правому краю",
        "align_justify": "По ширине",
    },
    "ja": {
        "font_name": "フォント名",
        "font_size": "フォントサイズ",
        "font_decrease": "フォントサイズを小さく",
        "font_increase": "フォントサイズを大きく",
        "bold": "太字",
        "italic": "斜体",
        "underline": "下線",
        "strikeout": "取り消し線",
        "superscript": "上付き文字",
        "subscript": "下付き文字",
        "alignment": "段落の配置",
        "font_color": "フォントの色",
        "highlight_color": "強調表示の色",
        "clear_formatting": "書式をクリア",
        "align_left": "左揃え",
        "align_center": "中央揃え",
        "align_right": "右揃え",
        "align_justify": "両端揃え",
    },
}

# Keep the extra palette actions and mixed-selection feedback localized too.
for _lang, _messages in {
    "en": ("Automatic", "No highlight", "Mixed", "Enter a positive font size in points"),
    "pt": ("Automática", "Sem realce", "Misto", "Digite um tamanho positivo em pontos"),
    "es": ("Automático", "Sin resaltado", "Mixto", "Introduzca un tamaño positivo en puntos"),
    "de": ("Automatisch", "Keine Hervorhebung", "Gemischt", "Positive Schriftgröße in Punkt eingeben"),
    "fr": ("Automatique", "Sans surlignage", "Mixte", "Saisissez une taille positive en points"),
    "it": ("Automatico", "Nessuna evidenziazione", "Misto", "Inserisci una dimensione positiva in punti"),
    "pl": ("Automatyczny", "Bez wyróżnienia", "Mieszane", "Wpisz dodatni rozmiar w punktach"),
    "nl": ("Automatisch", "Geen markering", "Gemengd", "Voer een positieve grootte in punten in"),
    "ru": ("Автоматически", "Без выделения", "Смешанное", "Введите положительный размер в пунктах"),
    "ja": ("自動", "強調表示なし", "混在", "正のポイント数を入力してください"),
}.items():
    TRANSLATIONS[_lang].update(zip(
        ("automatic_color", "no_highlight", "mixed", "invalid_font_size"), _messages))

FORMAT_PROPERTIES = tuple(sorted((
    "CharFontName", "CharHeight", "CharWeight", "CharPosture",
    "CharUnderline", "CharStrikeout", "CharEscapement", "ParaAdjust",
    "CharColor", "CharBackColor", "CharBackTransparent",
)))

LANGUAGE_COMMANDS = {
    "org.ravic.minitoolbar.extension:LanguageAuto": "auto",
    "org.ravic.minitoolbar.extension:LanguageEnglish": "en",
    "org.ravic.minitoolbar.extension:LanguagePortuguese": "pt",
    "org.ravic.minitoolbar.extension:LanguageSpanish": "es",
    "org.ravic.minitoolbar.extension:LanguageGerman": "de",
    "org.ravic.minitoolbar.extension:LanguageFrench": "fr",
    "org.ravic.minitoolbar.extension:LanguageItalian": "it",
    "org.ravic.minitoolbar.extension:LanguagePolish": "pl",
    "org.ravic.minitoolbar.extension:LanguageDutch": "nl",
    "org.ravic.minitoolbar.extension:LanguageRussian": "ru",
    "org.ravic.minitoolbar.extension:LanguageJapanese": "ja",
}

THEME_COMMANDS = {
    "org.ravic.minitoolbar.extension:ThemeAuto": "auto",
    "org.ravic.minitoolbar.extension:ThemeLight": "light",
    "org.ravic.minitoolbar.extension:ThemeDark": "dark",
}


def log(msg):
    if not LOG_FILE: return
    if not DEBUG_LOGGING and msg.startswith(("POS ", "DIAG:", "a11y:", "a11y DFS search")):
        return
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 512 * 1024:
            os.replace(LOG_FILE, LOG_FILE + ".1")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] {msg}\n")
    except:
        pass


class AL(unohelper.Base, XActionListener):
    def __init__(self, fn):
        self.fn = fn
    def actionPerformed(self, e):
        self.fn(e)
    def disposing(self, event):
        pass


class IL(unohelper.Base, XItemListener):
    def __init__(self, fn):
        self.fn = fn
    def itemStateChanged(self, e):
        self.fn(e)
    def disposing(self, e):
        pass


class FL(unohelper.Base, XFocusListener):
    def __init__(self, fn):
        self.fn = fn
    def focusGained(self, e):
        pass
    def focusLost(self, e):
        self.fn(e)
    def disposing(self, e):
        pass


class IconAction(unohelper.Base, XMouseListener, XKeyListener, XFocusListener):
    """Keyboard and pointer activation for borderless popup image controls."""
    def __init__(self, action, paint):
        self.action, self.paint = action, paint
        self.pressed = self.hover = self.focus = False

    def mousePressed(self, event):
        from com.sun.star.awt.MouseButton import LEFT
        self.pressed = bool(event.Buttons & LEFT)
        if self.pressed:
            event.Source.setFocus()

    def mouseReleased(self, event):
        pressed, self.pressed = self.pressed, False
        rect = event.Source.getPosSize()
        if pressed and 0 <= event.X < rect.Width and 0 <= event.Y < rect.Height:
            self.action()

    def mouseEntered(self, event):
        self.hover = True
        self.paint(self.hover, self.focus)

    def mouseExited(self, event):
        self.hover = False
        self.paint(self.hover, self.focus)

    def focusGained(self, event):
        self.focus = True
        self.paint(self.hover, self.focus)

    def focusLost(self, event):
        self.focus = False
        self.pressed = False
        self.paint(self.hover, self.focus)

    def keyPressed(self, event):
        from com.sun.star.awt.Key import RETURN, SPACE
        if event.KeyCode in (RETURN, SPACE):
            self.action()

    def keyReleased(self, event):
        pass

    def disposing(self, event):
        pass


class SelectionCallback(unohelper.Base, XCallback):
    """Coalesce selection events on LibreOffice's own UI message queue."""
    def __init__(self, owner):
        self.owner = owner

    def notify(self, data):
        self.owner._flush_selection_update()


class DocumentInputHandler(unohelper.Base, XMouseClickHandler, XKeyHandler, XWindowListener):
    """Observe Writer input at the controller; never consume editing events."""
    def __init__(self, owner, ctrl):
        self.owner, self.ctrl = owner, ctrl

    def mousePressed(self, event):
        try:
            self.owner._document_mouse_event(self.ctrl, event, released=False)
        except Exception:
            log(f"Input err: {traceback.format_exc()}")
        return False

    def mouseReleased(self, event):
        try:
            self.owner._document_mouse_event(self.ctrl, event, released=True)
        except Exception:
            log(f"Input err: {traceback.format_exc()}")
        return False

    def keyPressed(self, event):
        self.owner._document_mouse_down = False
        self.owner.mouse_at = 0
        self.owner._a11y_cache = None
        self.owner.keyPressed(event)
        return False

    def keyReleased(self, event):
        return False

    def windowResized(self, event):
        self.owner._document_view_changed(self.ctrl)

    def windowMoved(self, event):
        self.owner._document_view_changed(self.ctrl)

    def windowShown(self, event):
        self.owner._document_view_changed(self.ctrl)

    def windowHidden(self, event):
        if self.ctrl.getFrame() == self.owner.last_frame:
            self.owner._hide()

    def disposing(self, event):
        self.owner.disposing(event)


class MiniToolbarExtension(
    unohelper.Base, XJobExecutor, XJob, XServiceInfo,
    XSelectionChangeListener, XMouseListener, XMouseMotionListener,
    XKeyListener, XFocusListener, XDispatchProvider, XDispatch,
):
    def __init__(self, ctx):
        self.ctx = ctx
        set_paths(ctx)
        self.mouse_pos = Point(-1, -1)
        self.mouse_at = 0
        self.dialog = None
        self._dialog_theme_name = None
        self.color_popup = None
        self.align_popup = None
        self.color_mode = None
        self._lsnr = []
        self.active_docs = {}
        self.last_frame = None
        self._chrome_done = False
        self._busy = False
        self._syncing_ui = False
        self._config_cache = {}
        self._desktop = None
        self._callback_service = None
        self._selection_callback = SelectionCallback(self)
        self._selection_callback_pending = False
        self._pending_selection_ctrl = None
        self._input_handlers = {}
        self._document_mouse_down = False
        self._placement_bounds = None
        self._dragging = False
        self._drag_moved = False
        self._drag_start_screen = Point(0, 0)
        self._drag_start_dialog = Point(0, 0)
        self._drag_control_names = set()
        self._btn_commands = {}
        self._button_visuals = {}
        self._image_button_names = set()
        self._graphic_cache = {}
        self._graphic_provider = None
        self._hovered_button = None
        self._focused_button = None
        self._pressed_btn_name = None
        self._last_cursor_source = "none"
        self._cfg = self._load_cfg()
        self._status_listeners = {}
        log("--- MiniToolbar performance/selection update ---")

    # ── Config ──────────────────────────────────────────────────────
    def _load_cfg(self):
        cfg = {}
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.loads(f.read())
                if isinstance(loaded, dict):
                    cfg = loaded
        except:
            pass
        cfg.setdefault("enabled", False)
        cfg.setdefault("large", False)
        if (cfg.get("language") != "auto"
                and cfg.get("language") not in TRANSLATIONS):
            cfg["language"] = "auto"
        if cfg.get("theme") not in ("auto", "light", "dark"):
            cfg["theme"] = "dark"
        return cfg

    def _save_cfg(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(json.dumps(self._cfg, ensure_ascii=False, indent=2))
        except:
            pass

    def _is_large(self):
        return self._cfg.get("large", False)

    def _theme(self):
        return THEMES[self._resolved_theme_name()]

    def _read_config_value(self, node_path, property_name, default=None):
        key = (node_path, property_name)
        now = time.monotonic()
        cached = self._config_cache.get(key)
        if cached and now < cached[0]:
            return cached[1]
        try:
            provider = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.configuration.ConfigurationProvider", self.ctx)
            node = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
            node.Name = "nodepath"
            node.Value = node_path
            access = provider.createInstanceWithArguments(
                "com.sun.star.configuration.ConfigurationAccess", (node,))
            try:
                value = access.getByName(property_name)
            except:
                value = getattr(access, property_name, default)
        except:
            value = default
        self._config_cache[key] = (now + CONFIG_CACHE_SECONDS, value)
        return value

    def _resolved_theme_name(self):
        selected = self._cfg.get("theme", "dark")
        if selected in THEMES:
            return selected

        now = time.monotonic()
        cached = self._config_cache.get("resolved_theme")
        if cached and now < cached[0]:
            return cached[1]

        # LibreOffice: 0 = automatic, 1 = light, 2 = dark.
        try:
            appearance = int(self._read_config_value(
                "/org.openoffice.Office.Common/Appearance",
                "ApplicationAppearance", 0))
        except:
            appearance = 0
        detected = {1: "light", 2: "dark"}.get(appearance)
        if not detected:
            detected = self._theme_from_style_settings() or self._system_theme_name() or "light"
        self._config_cache["resolved_theme"] = (now + CONFIG_CACHE_SECONDS, detected)
        return detected

    def _theme_from_style_settings(self):
        windows = []
        try:
            frame = self.last_frame
            if not frame:
                ctrl = self._get_ctrl()
                frame = ctrl.getFrame() if ctrl else None
            if frame:
                windows.extend((
                    frame.getContainerWindow(), frame.getComponentWindow()))
        except:
            pass
        try:
            if self.dialog and self.dialog.getPeer():
                windows.append(self.dialog.getPeer())
        except:
            pass

        supplier_type = None
        try:
            supplier_type = uno.getClass(
                "com.sun.star.awt.XStyleSettingsSupplier")
        except:
            pass

        for window in windows:
            if not window:
                continue
            candidates = [window]
            try:
                peer = window.getPeer()
                if peer:
                    candidates.append(peer)
            except:
                pass
            for candidate in candidates:
                settings = None
                try:
                    settings = candidate.StyleSettings
                except:
                    pass
                if settings is None and supplier_type is not None:
                    try:
                        supplier = uno.queryInterface(supplier_type, candidate)
                        if supplier:
                            settings = supplier.StyleSettings
                    except:
                        pass
                if settings is None:
                    continue
                for property_name in (
                        "DialogColor", "MenuColor", "FaceColor", "WindowColor"):
                    try:
                        color = int(getattr(settings, property_name)) & 0xFFFFFF
                        return "dark" if self._color_luminance(color) < 128 else "light"
                    except:
                        pass
        return None

    def _system_theme_name(self):
        if sys.platform.startswith("win"):
            try:
                import winreg
                path = (r"Software\Microsoft\Windows\CurrentVersion\Themes"
                        r"\Personalize")
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                    value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return "light" if int(value) else "dark"
            except:
                pass
        theme_hint = " ".join((
            os.environ.get("GTK_THEME", ""),
            os.environ.get("XDG_CURRENT_DESKTOP", ""),
            os.environ.get("COLORFGBG", ""),
        )).lower()
        if "dark" in theme_hint:
            return "dark"
        if "light" in theme_hint:
            return "light"
        return None

    @staticmethod
    def _color_luminance(color):
        red = (color >> 16) & 0xFF
        green = (color >> 8) & 0xFF
        blue = color & 0xFF
        return 0.299 * red + 0.587 * green + 0.114 * blue

    def _get_ui_locale(self):
        locale = self._read_config_value(
            "/org.openoffice.Setup/L10N", "ooLocale", "")
        if locale:
            return str(locale)
        locale = self._read_config_value(
            "/org.openoffice.System/L10N", "UILocale", "")
        if locale:
            return str(locale)
        return os.environ.get("LC_ALL") or os.environ.get("LANG") or "en-US"

    def _language(self):
        language = self._cfg.get("language", "auto")
        if language in TRANSLATIONS:
            return language
        locale = self._get_ui_locale().lower().replace("_", "-")
        language = locale.split("-", 1)[0]
        if language in TRANSLATIONS:
            return language
        return "en"

    def _tr(self, key):
        language = self._language()
        return TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(
            key, TRANSLATIONS["en"].get(key, key))

    def _scr_w(self):
        try:
            if hasattr(self, "dialog") and self.dialog:
                model = self.dialog.getModel()
                from com.sun.star.util.MeasureUnit import APPFONT
                sz = self.dialog.getPeer().convertSizeToPixel(Size(model.Width, model.Height), APPFONT)
                return sz.Width
        except:
            pass
        return L_SCR_W if self._is_large() else N_SCR_W

    def _scr_h(self):
        try:
            if hasattr(self, "dialog") and self.dialog:
                model = self.dialog.getModel()
                from com.sun.star.util.MeasureUnit import APPFONT
                sz = self.dialog.getPeer().convertSizeToPixel(Size(model.Width, model.Height), APPFONT)
                return sz.Height
        except:
            pass
        return L_SCR_H if self._is_large() else N_SCR_H

    def _half_w(self):
        return (self._scr_w() // 2)

    def _get_scale_factors(self):
        try:
            if hasattr(self, "dialog") and self.dialog:
                from com.sun.star.util.MeasureUnit import APPFONT
                sz = self.dialog.getPeer().convertSizeToPixel(Size(100, 100), APPFONT)
                return sz.Width / 100.0, sz.Height / 100.0
        except:
            pass
        return 2.2, 2.2

    # ── XJobExecutor ────────────────────────────────────────────────
    def trigger(self, args):
        if args == "activate":
            self._cfg["enabled"] = not self._cfg.get("enabled", False)
            self._save_cfg()
            if self._cfg["enabled"]:
                self._register()
                log("ATIVADA")
            else:
                self._unregister()
                self._hide()
                log("DESATIVADA")
        elif args == "toggle_large":
            self._cfg["large"] = not self._cfg.get("large", False)
            self._save_cfg()
            self._destroy_dialog()
            log(f"Icones grandes: {self._cfg['large']}")
            if self._cfg.get("enabled"):
                ctrl = self._get_ctrl()
                if ctrl:
                    sel, text = self._get_text_selection(ctrl)
                    if sel and text:
                        self._show_toolbar(ctrl)
        else:
            if self._cfg.get("enabled"):
                self._register()
                log("Auto-ativada")

    # ── XDispatchProvider ───────────────────────────────────────────
    def queryDispatch(self, url, target_frame_name, search_flags):
        if url.Complete.startswith("org.ravic.minitoolbar.extension:"):
            return self
        return None

    def queryDispatches(self, requests):
        ret = []
        for r in requests:
            ret.append(self.queryDispatch(r.URL, r.TargetFrameName, r.SearchFlags))
        return tuple(ret)

    # ── XDispatch ───────────────────────────────────────────────────
    def dispatch(self, url, args):
        cmd = url.Complete
        log(f"Dispatch command: {cmd}")
        if cmd == "org.ravic.minitoolbar.extension:Enable":
            self._cfg["enabled"] = True
            self._save_cfg()
            self._register()
            log("ATIVADA")
            self._update_all_menu_states()
        elif cmd == "org.ravic.minitoolbar.extension:Disable":
            self._cfg["enabled"] = False
            self._save_cfg()
            self._unregister()
            self._hide()
            log("DESATIVADA")
            self._update_all_menu_states()
        elif cmd == "org.ravic.minitoolbar.extension:LargeIcons":
            self._cfg["large"] = True
            self._save_cfg()
            self._destroy_dialog()
            log("Icones grandes: True")
            self._update_all_menu_states()
            if self._cfg.get("enabled"):
                ctrl = self._get_ctrl()
                if ctrl:
                    sel, text = self._get_text_selection(ctrl)
                    if sel and text:
                        self._show_toolbar(ctrl)
        elif cmd == "org.ravic.minitoolbar.extension:SmallIcons":
            self._cfg["large"] = False
            self._save_cfg()
            self._destroy_dialog()
            log("Icones grandes: False")
            self._update_all_menu_states()
            if self._cfg.get("enabled"):
                ctrl = self._get_ctrl()
                if ctrl:
                    sel, text = self._get_text_selection(ctrl)
                    if sel and text:
                        self._show_toolbar(ctrl)
        elif cmd in LANGUAGE_COMMANDS:
            self._cfg["language"] = LANGUAGE_COMMANDS[cmd]
            self._save_cfg()
            self._destroy_dialog()
            log(f"Idioma: {self._cfg['language']}")
            self._update_all_menu_states()
            self._show_toolbar_for_current_selection()
        elif cmd in THEME_COMMANDS:
            self._cfg["theme"] = THEME_COMMANDS[cmd]
            self._save_cfg()
            self._destroy_dialog()
            log(f"Tema: {self._cfg['theme']}")
            self._update_all_menu_states()
            self._show_toolbar_for_current_selection()

    def addStatusListener(self, listener, url):
        cmd = url.Complete
        if cmd not in self._status_listeners:
            self._status_listeners[cmd] = []
        self._status_listeners[cmd].append(listener)
        self._notify_listener(listener, url)

    def removeStatusListener(self, listener, url):
        cmd = url.Complete
        if cmd in self._status_listeners:
            try:
                self._status_listeners[cmd].remove(listener)
            except ValueError:
                pass

    def _notify_listener(self, listener, url):
        try:
            state = False
            if url.Complete == "org.ravic.minitoolbar.extension:Enable":
                state = self._cfg.get("enabled", False)
            elif url.Complete == "org.ravic.minitoolbar.extension:Disable":
                state = not self._cfg.get("enabled", False)
            elif url.Complete == "org.ravic.minitoolbar.extension:LargeIcons":
                state = self._cfg.get("large", False)
            elif url.Complete == "org.ravic.minitoolbar.extension:SmallIcons":
                state = not self._cfg.get("large", False)
            elif url.Complete in LANGUAGE_COMMANDS:
                state = self._cfg.get("language", "auto") == LANGUAGE_COMMANDS[url.Complete]
            elif url.Complete in THEME_COMMANDS:
                state = self._cfg.get("theme", "dark") == THEME_COMMANDS[url.Complete]

            event = FeatureStateEvent()
            event.FeatureURL = url
            event.Source = self
            event.IsEnabled = True
            event.State = state
            
            listener.statusChanged(event)
        except Exception as e:
            log(f"Error notifying listener: {e}")

    def _update_all_menu_states(self):
        for cmd, listeners in self._status_listeners.items():
            for listener in list(listeners):
                try:
                    url = uno.createUnoStruct("com.sun.star.util.URL")
                    url.Complete = cmd
                    if ":" in cmd:
                        parts = cmd.split(":", 1)
                        url.Protocol = parts[0] + ":"
                        url.Path = parts[1]
                    else:
                        url.Protocol = ""
                        url.Path = cmd
                    self._notify_listener(listener, url)
                except Exception as e:
                    log(f"Error in _update_all_menu_states: {e}")

    def _destroy_dialog(self):
        previous = self._syncing_ui
        self._syncing_ui = True
        self._hide()
        self._hide_color_popup(dispose=True)
        self._hide_align_popup(dispose=True)
        if self.dialog:
            try:
                self.dialog.dispose()
            except:
                pass
            self.dialog = None
            self._chrome_done = False
            self._dragging = False
            self._drag_control_names = set()
        self._dialog_theme_name = None
        self._lsnr.clear()
        self._btn_commands.clear()
        self._button_visuals.clear()
        self._image_button_names.clear()
        self._graphic_cache.clear()
        self._hovered_button = self._focused_button = None
        self._combo_committed_text = {}
        self._syncing_ui = previous

    def _show_toolbar_for_current_selection(self):
        if not self._cfg.get("enabled"):
            return
        ctrl = self._get_ctrl()
        if ctrl:
            sel, text = self._get_text_selection(ctrl)
            if sel and text:
                self._show_toolbar(ctrl)

    # ── XJob ────────────────────────────────────────────────────────
    def execute(self, args):
        if self._cfg.get("enabled"):
            self._register()
            log("Auto-ativada via XJob")
        return ()

    # ── Listener registration ───────────────────────────────────────
    def _get_desktop(self):
        if self._desktop is None:
            self._desktop = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", self.ctx)
        return self._desktop

    def _register(self):
        try:
            documents = self._get_desktop().getComponents().createEnumeration()
            while documents.hasMoreElements():
                doc = documents.nextElement()
                if not doc.supportsService("com.sun.star.text.TextDocument"):
                    continue
                controllers = doc.getControllers()
                while controllers.hasMoreElements():
                    ctrl = controllers.nextElement()
                    if any(item[0] == ctrl for item in self.active_docs.values()):
                        continue
                    frame = ctrl.getFrame()
                    windows = []
                    for win in (frame.getContainerWindow(), frame.getComponentWindow()):
                        if win and not any(existing == win for existing in windows):
                            windows.append(win)
                    ctrl.addSelectionChangeListener(self)
                    self.active_docs[id(ctrl)] = (ctrl, tuple(windows))
                    handler = DocumentInputHandler(self, ctrl)
                    self._input_handlers[id(ctrl)] = handler
                    for method in ("addMouseClickHandler", "addKeyHandler"):
                        try:
                            getattr(ctrl, method)(handler)
                        except Exception:
                            pass
                    try:
                        ctrl.addEventListener(self)
                    except Exception:
                        pass
                    for win in windows:
                        try:
                            win.addWindowListener(handler)
                        except Exception:
                            pass
                        for method in ("addMouseListener", "addKeyListener"):
                            try:
                                getattr(win, method)(self)
                            except Exception:
                                pass
        except:
            log(f"Reg err: {traceback.format_exc()}")

    def _unregister(self):
        self._pending_selection_ctrl = None
        self._document_mouse_down = False
        for ctrl, windows in tuple(self.active_docs.values()):
            self._detach_controller(ctrl, windows)
        self.active_docs.clear()
        self.last_frame = None
        self._a11y_cache = None

    def _detach_controller(self, ctrl, windows):
        handler = self._input_handlers.pop(id(ctrl), None)
        if handler is not None:
            for method in ("removeMouseClickHandler", "removeKeyHandler"):
                try:
                    getattr(ctrl, method)(handler)
                except Exception:
                    pass
        for method in ("removeSelectionChangeListener", "removeEventListener"):
            try:
                getattr(ctrl, method)(self)
            except Exception:
                pass
        for win in windows:
            if handler is not None:
                try:
                    win.removeWindowListener(handler)
                except Exception:
                    pass
            for method in ("removeMouseListener", "removeKeyListener"):
                try:
                    getattr(win, method)(self)
                except Exception:
                    pass

    # ── XSelectionChangeListener ────────────────────────────────────
    def selectionChanged(self, event):
        if self._busy or not self._cfg.get("enabled"):
            return
        if self._document_mouse_down:
            return
        self._queue_selection_update(event.Source)

    def _document_mouse_event(self, ctrl, event, released):
        if not self._cfg.get("enabled"):
            return
        from com.sun.star.awt.MouseButton import LEFT
        if not (event.Buttons & LEFT):
            return
        self._document_mouse_down = not released
        self.mouse_pos = self._cursor_screen_point(event)
        self.mouse_at = time.monotonic()
        self._a11y_cache = None
        if released:
            self._queue_selection_update(ctrl)
        else:
            self._pending_selection_ctrl = None
            self._hide()
        if DEBUG_LOGGING:
            log(f"POS input released={released} mouse={self._fmt_pt(self.mouse_pos)}")

    def _document_view_changed(self, ctrl):
        if self._busy or not self._cfg.get("enabled"):
            return
        if ctrl.getFrame() != self.last_frame:
            return
        self._placement_bounds = None
        self._a11y_cache = None
        self.mouse_at = 0
        self._hide()
        self._queue_selection_update(ctrl)

    def _queue_selection_update(self, ctrl):
        self._pending_selection_ctrl = ctrl
        if self._selection_callback_pending:
            return
        try:
            if self._callback_service is None:
                self._callback_service = self.ctx.ServiceManager.createInstanceWithContext(
                    "com.sun.star.awt.AsyncCallback", self.ctx)
            self._selection_callback_pending = True
            self._callback_service.addCallback(self._selection_callback, None)
        except Exception:
            self._selection_callback_pending = False
            self._flush_selection_update()

    def _flush_selection_update(self):
        self._selection_callback_pending = False
        ctrl = self._pending_selection_ctrl
        self._pending_selection_ctrl = None
        try:
            if ctrl is None or self._busy or self._document_mouse_down or not self._cfg.get("enabled"):
                return
            # A queued event can outlive focus changes or document disposal.
            current = self._get_desktop().getCurrentComponent()
            if current is None or current.getCurrentController() != ctrl:
                return
            self._hide_color_popup()
            self._hide_align_popup()
            sel, selected = self._get_text_selection(ctrl)
            if sel and selected:
                self._show_toolbar(ctrl)
            else:
                self._hide()
        except:
            log(f"Sel err: {traceback.format_exc()}")

    # ── XMouseListener ──────────────────────────────────────────────
    def mouseReleased(self, event):
        if self._dragging:
            was_moved = self._drag_moved
            pressed = self._pressed_btn_name
            self._finish_drag()
            # Only fire button action if the mouse did NOT move (pure click)
            if not was_moved and pressed:
                cmd = self._btn_commands.get(pressed)
                if cmd:
                    log(f"Click detected on btn={pressed} cmd={cmd}")
                    self._on_btn_click(cmd)
            return
        if self._is_toolbar_source(event.Source) or self._is_combo_source(event.Source):
            return
        if not self._cfg.get("enabled"):
            return
        try:
            self.mouse_pos = self._cursor_screen_point(event)
            self.mouse_at = time.monotonic()
            if DEBUG_LOGGING:
                log("POS mouseReleased "
                    f"src={self._source_name(event.Source)} "
                    f"local=({getattr(event, 'X', '?')},{getattr(event, 'Y', '?')}) "
                    f"screen={self._fmt_pt(self.mouse_pos)} "
                    f"via={self._last_cursor_source}")
            ctrl = self._get_ctrl()
            if ctrl:
                self._queue_selection_update(ctrl)
        except:
            pass

    def mousePressed(self, event):
        if self._is_combo_source(event.Source):
            return
        if self._is_toolbar_source(event.Source):
            from com.sun.star.awt.MouseButton import LEFT
            if not (event.Buttons & LEFT):
                return
            # Record which button was pressed for click detection
            try:
                model = event.Source.getModel()
                self._pressed_btn_name = getattr(model, "Name", "")
                if self._pressed_btn_name in self._btn_commands:
                    event.Source.setFocus()
            except:
                self._pressed_btn_name = None
            self._start_drag(event)
            return
        if not self._cfg.get("enabled"):
            return
        self._pending_selection_ctrl = None
        self._a11y_cache = None
        try:
            self.mouse_pos = self._cursor_screen_point(event)
            self.mouse_at = time.monotonic()
            if DEBUG_LOGGING:
                log("POS mousePressed "
                    f"src={self._source_name(event.Source)} "
                    f"local=({getattr(event, 'X', '?')},{getattr(event, 'Y', '?')}) "
                    f"screen={self._fmt_pt(self.mouse_pos)} "
                    f"via={self._last_cursor_source}")
        except:
            pass
        self._hide()
        self._hide_color_popup()

    def mouseEntered(self, event):
        self._hovered_button = self._source_name(event.Source)
        self._paint_button(self._hovered_button)

    def mouseExited(self, event):
        name = self._hovered_button
        self._hovered_button = None
        self._paint_button(name)

    def focusGained(self, event):
        self._focused_button = self._source_name(event.Source)
        self._paint_button(self._focused_button)

    def focusLost(self, event):
        name = self._focused_button
        self._focused_button = None
        self._paint_button(name)

    # ── XMouseMotionListener ────────────────────────────────────────
    def mouseDragged(self, event):
        self._drag_toolbar(event)

    def mouseMoved(self, event):
        pass

    # ── XKeyListener ────────────────────────────────────────────────
    def keyPressed(self, event):
        try:
            from com.sun.star.awt.Key import ESCAPE, RETURN, SPACE
            name = ""
            try:
                name = event.Source.getModel().Name
            except Exception:
                pass
            toolbar_source = self._is_toolbar_source(event.Source) or self._is_combo_source(event.Source)
            popup_source = name in ("ResetColor", "Lft", "Ctr", "Rgt", "Jst") or name in {
                f"c{i}" for i in range(len(COLOR_PALETTE))}
            if not toolbar_source:
                self.mouse_at = 0
                self._a11y_cache = None
            if event.KeyCode == ESCAPE:
                self._pending_selection_ctrl = None
                # Do not commit a partially typed value when cancelling.
                previous = self._syncing_ui
                self._syncing_ui = True
                try:
                    self._hide()
                    if (toolbar_source or popup_source) and self.last_frame:
                        self.last_frame.getComponentWindow().setFocus()
                finally:
                    self._syncing_ui = previous
                return
            if event.KeyCode in (RETURN, SPACE) and name in self._btn_commands:
                self._on_btn_click(self._btn_commands[name])
                return
            if event.KeyCode == RETURN and name in ("FontCombo", "SizeCombo"):
                changed = self._on_size_changed() if name == "SizeCombo" else self._on_font_changed()
                if changed and self.last_frame:
                    self.last_frame.getComponentWindow().setFocus()
        except Exception:
            log(f"Key press err: {traceback.format_exc()}")

    def keyReleased(self, event):
        pass

    def _start_drag(self, event):
        if not self.dialog:
            return
        try:
            screen = self._cursor_screen_point(event)
            pos = self._dialog_screen_rect(self.dialog)
            self._dragging = True
            self._drag_moved = False
            self._drag_start_screen = screen
            self._drag_start_dialog = Point(pos[0], pos[1])
            self._hide_color_popup()
            self._hide_align_popup()
        except:
            self._dragging = False

    def _drag_toolbar(self, event):
        if not self._dragging or not self.dialog:
            return
        try:
            screen = self._cursor_screen_point(event)
            dx = screen.X - self._drag_start_screen.X
            dy = screen.Y - self._drag_start_screen.Y
            if abs(dx) >= DRAG_THRESHOLD or abs(dy) >= DRAG_THRESHOLD:
                self._drag_moved = True
            target = Point(self._drag_start_dialog.X + dx,
                           self._drag_start_dialog.Y + dy)
            target = self._clamp(target, self.last_frame)
            self._position_dialog(self.dialog, target, self._scr_w(), self._scr_h())
        except:
            pass

    def _finish_drag(self):
        self._dragging = False
        self._drag_moved = False
        self._pressed_btn_name = None

    def _is_combo_source(self, source):
        if not source:
            return False
        try:
            model = source.getModel()
            name = getattr(model, "Name", "")
            return name in ("FontCombo", "SizeCombo")
        except:
            return False

    def _is_toolbar_source(self, source):
        if not self.dialog or not source:
            return False
        try:
            if source == self.dialog:
                return True
        except:
            pass
        try:
            model = source.getModel()
            name = getattr(model, "Name", "")
            return name in self._drag_control_names
        except:
            return False

    def _fmt_pt(self, p):
        if not p:
            return "None"
        try:
            return f"({int(p.X)},{int(p.Y)})"
        except:
            return str(p)

    def _fmt_rect(self, r):
        if not r:
            return "None"
        try:
            return f"({int(r[0])},{int(r[1])},{int(r[2])},{int(r[3])})"
        except:
            return str(r)

    def _source_name(self, source):
        try:
            model = source.getModel()
            name = getattr(model, "Name", "")
            if name:
                return name
        except:
            pass
        try:
            return source.getImplementationName()
        except:
            pass
        try:
            return source.__class__.__name__
        except:
            return "unknown"

    def _cursor_screen_point(self, event=None):
        if event:
            try:
                origin = self._screen_origin(event.Source)
                if origin:
                    self._last_cursor_source = "event_origin"
                    return Point(origin.X + event.X, origin.Y + event.Y)
            except:
                pass
            p = self._event_hwnd_screen_point(event)
            if p:
                self._last_cursor_source = "event_hwnd"
                return p
        p = self._win32_cursor_logical_point()
        if p:
            self._last_cursor_source = "win32"
            return p
        # Local event coordinates must never masquerade as screen coordinates.
        self._last_cursor_source = "unknown"
        return Point(-1, -1)

    def _event_hwnd_screen_point(self, event):
        if not sys.platform.startswith("win"):
            return None
        try:
            import ctypes
            from ctypes import wintypes
            h = self._get_handle(event.Source)
            if not h:
                return None

            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = PT(int(event.X), int(event.Y))
            if ctypes.windll.user32.ClientToScreen(
                    wintypes.HWND(h), ctypes.byref(pt)):
                return Point(int(pt.x), int(pt.y))
        except:
            pass
        return None

    def _win32_cursor_logical_point(self):
        if not sys.platform.startswith("win"):
            return None
        try:
            import ctypes

            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = PT()
            if not ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
                return None
            # Same process/thread DPI coordinate space as ClientToScreen.
            # Scaling against the primary monitor breaks secondary monitors.
            return Point(int(pt.x), int(pt.y))
        except:
            return None

    def _win32_work_area(self, point=None):
        if not sys.platform.startswith("win"):
            return None
        try:
            import ctypes
            from ctypes import wintypes
            u32 = ctypes.windll.user32

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD),
                            ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD)]

            if point is not None:
                monitor_from_point = u32.MonitorFromPoint
                monitor_from_point.argtypes = [wintypes.POINT, wintypes.DWORD]
                monitor_from_point.restype = wintypes.HANDLE
                monitor = monitor_from_point(wintypes.POINT(int(point.X), int(point.Y)), 2)
                info = MONITORINFO()
                info.cbSize = ctypes.sizeof(info)
                if monitor and u32.GetMonitorInfoW(wintypes.HANDLE(monitor), ctypes.byref(info)):
                    r = info.rcWork
                    return (int(r.left), int(r.top),
                            int(r.right - r.left), int(r.bottom - r.top))
            SPI_GETWORKAREA = 0x0030
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(
                    SPI_GETWORKAREA, 0, ctypes.byref(r), 0):
                return (int(r.left), int(r.top),
                        int(r.right - r.left),
                        int(r.bottom - r.top))
        except:
            pass
        return None

    def _toolkit_work_area(self):
        try:
            tk = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.awt.Toolkit", self.ctx)
            a = tk.getWorkArea()
            return (int(a.X), int(a.Y), int(a.Width), int(a.Height))
        except:
            return None

    # ── Selection helpers ───────────────────────────────────────────
    def _get_ctrl(self):
        try:
            # Controls must continue to format the document that owns the bar.
            if self.dialog and self.dialog.isVisible() and self.last_frame:
                return self.last_frame.getController()
            doc = self._get_desktop().getCurrentComponent()
            if doc:
                return doc.getCurrentController()
        except Exception:
            pass
        return None

    def _get_text_selection(self, ctrl):
        """Return ranges and presence; never copy selected document contents."""
        try:
            sel = ctrl.getSelection()
            if not sel or not sel.supportsService("com.sun.star.text.TextRanges"):
                return None, False
            for i in range(sel.getCount()):
                part = sel.getByIndex(i)
                text = part.getText()
                try:
                    selected = text.compareRegionStarts(part.getStart(), part.getEnd()) != 0
                except Exception:
                    cursor = text.createTextCursorByRange(part)
                    selected = not cursor.isCollapsed()
                if selected:
                    return sel, True
        except Exception:
            pass
        return None, False

    def _screen_origin(self, obj):
        try:
            return obj.getAccessibleContext().getLocationOnScreen()
        except:
            pass
        try:
            return obj.getLocationOnScreen()
        except:
            pass
        # XWindow.getPosSize is parent-relative, not an absolute screen origin.
        return self._origin_hwnd(obj)

    def _origin_hwnd(self, obj):
        if not sys.platform.startswith("win"):
            return None
        h = self._get_handle(obj)
        if not h:
            return None
        try:
            import ctypes
            from ctypes import wintypes

            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = PT(0, 0)
            if ctypes.windll.user32.ClientToScreen(
                    wintypes.HWND(h), ctypes.byref(pt)):
                return Point(int(pt.x), int(pt.y))
        except:
            pass
        return None

    def _get_handle(self, obj):
        if not obj:
            return None
        for c in (obj,):
            try:
                h = c.getWindowHandle((), SYSTEM_WIN32)
                if isinstance(h, (tuple, list)) and h:
                    h = h[0]
                return int(h)
            except:
                pass
        try:
            h = obj.getPeer().getWindowHandle((), SYSTEM_WIN32)
            if isinstance(h, (tuple, list)) and h:
                h = h[0]
            return int(h)
        except:
            return None

    # ── Toolbar positioning ─────────────────────────────────────────
    def _show_toolbar(self, ctrl):
        previous_busy, previous_sync = self._busy, self._syncing_ui
        self._busy = self._syncing_ui = True
        try:
            frame = ctrl.getFrame()
            if self.last_frame != frame:
                self._a11y_cache = None
            self.last_frame = frame
            self._ensure_dialog()
            self._refresh_toolbar_state(ctrl)
            self._placement_bounds = self._frame_ui_rect(frame, require_editor=True)
            self._selection_anchor_rect = None
            target = self._target_a11y(ctrl)
            source = "accessibility"
            if target is None:
                target, source = self._target_view_cursor(ctrl), "view"
            if target is None:
                target, source = self._target_mouse(ctrl), "mouse"
            if target is None:
                # Do not present an unrelated fixed position as a selection.
                self._hide()
                if DEBUG_LOGGING:
                    log("POS show no visible selection anchor")
                return
            sw, sh = self._scr_w(), self._scr_h()
            target = self._clamp(target, frame, sw, sh, avoid_selection=True)
            self._position_dialog(self.dialog, target, sw, sh)
            visible = self.dialog.isVisible()
            if not visible:
                self.dialog.setVisible(True)
            if not self._chrome_done:
                self._remove_chrome("MiniToolbar", sw, sh)
                self._chrome_done = True
                self._position_dialog(self.dialog, target, sw, sh)
            if not visible:
                frame.getComponentWindow().setFocus()
            if DEBUG_LOGGING:
                log(f"POS show source={source} anchor={self._selection_anchor_rect} "
                    f"bounds={self._placement_bounds} final={self._fmt_pt(target)} size=({sw},{sh})")
        except Exception:
            log(f"Show err: {traceback.format_exc()}")
        finally:
            self._placement_bounds = None
            self._busy, self._syncing_ui = previous_busy, previous_sync

    def _get_accessible_context(self, win):
        if not win:
            return None
        try:
            if hasattr(win, "getAccessibleContext"):
                acc = win.getAccessibleContext()
                if acc:
                    return acc
        except:
            pass
        try:
            import uno
            # Query XAccessible interface
            x_acc = win.queryInterface(uno.getTypeByName("com.sun.star.accessibility.XAccessible"))
            if x_acc:
                acc = x_acc.getAccessibleContext()
                if acc:
                    return acc
        except:
            pass
        return None

    def _target_a11y(self, ctrl):
        self._selection_anchor_rect = None
        try:
            frame = ctrl.getFrame()
            win = frame.getComponentWindow()
            acc = self._get_accessible_context(win)
            if not acc:
                acc = self._get_accessible_context(frame.getContainerWindow())
            if not acc:
                return None
            # Hit-test the active end first: usually just a handful of nodes.
            mouse_recent = self.mouse_at > 0 and time.monotonic() - self.mouse_at < RECENT_MOUSE_SECONDS
            point = self.mouse_pos if mouse_recent else None
            if point is not None:
                node = acc
                for _ in range(12):
                    pos = self._a11y_pos(node)
                    if pos is not None:
                        return pos
                    try:
                        origin = node.getLocationOnScreen()
                        child = node.getAccessibleAtPoint(Point(point.X - origin.X, point.Y - origin.Y))
                        child = child.getAccessibleContext() if child else None
                        if child is None or child == node:
                            break
                        node = child
                    except Exception:
                        break
            cached = getattr(self, "_a11y_cache", None)
            if cached and cached[0] == ctrl and cached[1].getCaretPosition() >= 0:
                pos = self._a11y_pos(cached[1])
                if pos is not None:
                    return pos
            node, visits = self._find_selected_a11y_node(acc, 0, 300)
            if DEBUG_LOGGING:
                log(f"a11y DFS search: visited {visits} nodes")
            if node:
                pos = self._a11y_pos(node)
                if pos is not None:
                    self._a11y_cache = (ctrl, node)
                    return pos
        except Exception:
            if DEBUG_LOGGING:
                log(f"a11y: {traceback.format_exc()}")
        self._a11y_cache = None
        return None

    def _find_selected_a11y_node(self, obj, visited_count=0, max_visits=300):
        # Lazy iterators bound BOTH node visits and child retrieval, including
        # pathological wide trees. Prefer the paragraph containing the caret.
        from com.sun.star.accessibility.AccessibleRole import (
            MENU, MENU_BAR, POPUP_MENU, SCROLL_BAR, STATUS_BAR, TOOL_BAR)
        excluded = (MENU, MENU_BAR, POPUP_MENU, SCROLL_BAR, STATUS_BAR, TOOL_BAR)
        stack, candidate = [iter((obj,))], None
        def children(node):
            for i in range(node.getAccessibleChildCount()):
                try:
                    child = node.getAccessibleChild(i)
                    yield child.getAccessibleContext()
                except Exception:
                    yield None
        while stack and visited_count < max_visits:
            try:
                node = next(stack[-1])
            except StopIteration:
                stack.pop()
                continue
            except Exception:
                stack.pop()
                continue
            visited_count += 1
            if node is None:
                continue
            try:
                if node.getAccessibleRole() in excluded:
                    continue
            except Exception:
                pass
            try:
                if node.getSelectionStart() != node.getSelectionEnd():
                    if node.getCaretPosition() >= 0 and self._a11y_pos(node) is not None:
                        return node, visited_count
                    if candidate is None and self._a11y_pos(node) is not None:
                        candidate = node
            except Exception:
                pass
            stack.append(children(node))
        return candidate, visited_count

    def _a11y_pos(self, obj, delta=None):
        try:
            start, end = int(obj.getSelectionStart()), int(obj.getSelectionEnd())
            count = int(obj.getCharacterCount())
            if count <= 0 or start < 0 or end < 0 or start == end:
                return None
            low, high = min(start, end), max(start, end)
            first = obj.getCharacterBounds(max(0, min(low, count - 1)))
            last = obj.getCharacterBounds(max(0, min(high - 1, count - 1)))
            origin = obj.getLocationOnScreen()
            a = (origin.X + first.X, origin.Y + first.Y, max(1, first.Width), max(1, first.Height))
            b = (origin.X + last.X, origin.Y + last.Y, max(1, last.Width), max(1, last.Height))
            try:
                prefer_end = obj.getCaretPosition() != low
            except Exception:
                prefer_end = end >= start
            if self.mouse_at > 0 and time.monotonic() - self.mouse_at < RECENT_MOUSE_SECONDS:
                def distance(rect):
                    return abs(rect[1] + rect[3] / 2 - self.mouse_pos.Y) + abs(rect[0] - self.mouse_pos.X) * 0.1
                prefer_end = distance(b) <= distance(a)
            anchor = selection_anchor(a, b, prefer_end)
            bounds = self._frame_ui_rect()
            if bounds:
                anchor = intersect_rects(anchor, bounds)
                if anchor is None:
                    return None
            self._selection_anchor_rect = anchor
            return Point(int(anchor[0] + anchor[2] // 2 - self._half_w()),
                         int(anchor[1] + anchor[3] + TOOLBAR_GAP))
        except Exception:
            return None

    def _target_view_cursor(self, ctrl):
        # Writer serializes cursor and visible layout bounds in the same unit.
        # Mapping these to the actual edit window includes scroll and zoom.
        try:
            bounds = self._frame_ui_rect(ctrl.getFrame(), require_editor=True)
            anchor = writer_view_anchor(ctrl.getViewData(), bounds, self._line_h(ctrl))
            if anchor is not None:
                self._selection_anchor_rect = anchor
                return Point(int(anchor[0] - self._half_w()), int(anchor[1] - self._scr_h() - TOOLBAR_GAP))
        except Exception:
            pass
        # Some non-Writer controllers expose a native caret instead.
        if not sys.platform.startswith("win"):
            return None
        try:
            import ctypes
            from ctypes import wintypes
            class GUIINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD)] + [
                    (name, wintypes.HWND) for name in ("hwndActive", "hwndFocus", "hwndCapture",
                    "hwndMenuOwner", "hwndMoveSize", "hwndCaret")] + [("rcCaret", wintypes.RECT)]
            u32 = ctypes.windll.user32
            handle = self._get_handle(ctrl.getFrame().getComponentWindow())
            if not handle:
                return None
            thread = u32.GetWindowThreadProcessId(wintypes.HWND(handle), None)
            info = GUIINFO()
            info.cbSize = ctypes.sizeof(info)
            if not u32.GetGUIThreadInfo(thread, ctypes.byref(info)) or not info.hwndCaret:
                return None
            origin = wintypes.POINT(info.rcCaret.left, info.rcCaret.top)
            if not u32.ClientToScreen(wintypes.HWND(info.hwndCaret), ctypes.byref(origin)):
                return None
            height = info.rcCaret.bottom - info.rcCaret.top
            if height <= 0:
                return None
            anchor = (origin.x, origin.y, max(1, info.rcCaret.right - info.rcCaret.left), height)
            bounds = self._frame_ui_rect(ctrl.getFrame())
            if bounds and not intersect_rects(anchor, bounds):
                return None
            self._selection_anchor_rect = anchor
            return Point(origin.x - self._half_w(), origin.y + height + TOOLBAR_GAP)
        except Exception:
            return None

    def _target_mouse(self, ctrl):
        if self.mouse_at <= 0 or time.monotonic() - self.mouse_at > RECENT_MOUSE_SECONDS:
            return None
        if self._last_cursor_source == "unknown":
            return None
        bounds = self._frame_ui_rect(ctrl.getFrame())
        anchor = (self.mouse_pos.X, self.mouse_pos.Y, 1, max(1, self._line_h(ctrl) // 2))
        if bounds and not intersect_rects(anchor, bounds):
            return None
        self._selection_anchor_rect = anchor
        return Point(self.mouse_pos.X - self._half_w(), anchor[1] + anchor[3] + TOOLBAR_GAP)

    def _target_fallback(self, frame):
        r = self._frame_ui_rect(frame)
        if r:
            return Point(r[0] + 200, r[1] + 200)
        o = self._screen_origin(frame.getComponentWindow())
        if o:
            return Point(o.X + 200, o.Y + 200)
        return Point(200, 200)

    def _clamp(self, target, frame=None, width=None, height=None, avoid_selection=False):
        if target is None:
            target = self._target_fallback(frame or self.last_frame)
        sw = width if width is not None else self._scr_w()
        sh = height if height is not None else self._scr_h()
        bounds = self._frame_ui_rect(frame or self.last_frame)
        work = self._win32_work_area(Point(target.X + sw // 2, target.Y))
        if work and bounds:
            bounds = intersect_rects(bounds, work) or bounds
        elif not bounds:
            bounds = work or self._toolkit_work_area()
        if not bounds:
            return target
        anchor = getattr(self, "_selection_anchor_rect", None) if avoid_selection else None
        x, y = clamp_position((target.X, target.Y), bounds, sw, sh,
                              UI_CLAMP_MARGIN, anchor, TOOLBAR_GAP)
        return Point(int(x), int(y))

    def _frame_ui_rect(self, frame=None, require_editor=False):
        if not frame:
            frame = self.last_frame
        if not frame:
            return None
        if self._placement_bounds is not None and frame == self.last_frame:
            return self._placement_bounds
        try:
            component = frame.getComponentWindow()
            rect = self._window_rect_in_frame(component, frame)
            if rect:
                # SwEditWin is the large content descendant; intermediate
                # containers also contain sidebar, rulers and scrollbars.
                window = component
                for _ in range(8):
                    try:
                        children = window.getWindows()
                    except Exception:
                        break
                    candidate = None
                    for child in children[:32]:
                        try:
                            p = child.getPosSize()
                            if p.Width <= 0 or p.Height <= 0 or not child.isVisible():
                                continue
                            area = p.Width * p.Height
                            if candidate is None or area > candidate[0]:
                                candidate = (area, child, p)
                        except Exception:
                            continue
                    if candidate is None or candidate[0] < rect[2] * rect[3] / 2:
                        break
                    _, window, p = candidate
                    rect = (rect[0] + p.X, rect[1] + p.Y, p.Width, p.Height)
                return rect
        except Exception:
            pass
        if require_editor:
            return None
        for getter in ("getComponentWindow", "getContainerWindow"):
            try:
                win = getattr(frame, getter)()
                r = self._screen_rect(win)
                if r and r[2] > 0 and r[3] > 0:
                    return r
            except:
                pass
        if sys.platform.startswith("win"):
            try:
                win = frame.getContainerWindow()
                r = self._top_window_rect(win)
                if r and r[2] > 0 and r[3] > 0:
                    return r
            except:
                pass
        return None

    def _dialog_screen_rect(self, dialog):
        rect = self._screen_rect(dialog)
        if rect is not None:
            return rect
        pos = dialog.getPosSize()
        return (pos.X, pos.Y, pos.Width, pos.Height)

    def _position_dialog(self, dialog, target, width, height):
        # UNO dialogs may use the owner's client origin even with parent=None.
        # Read the actual owner: a popup may stay still when its owner moves,
        # leaving a delta inferred from the popup's cached UNO position stale.
        origin = self._dialog_owner_origin(dialog)
        if origin is not None:
            offset_x, offset_y = origin.X, origin.Y
        else:
            pos = dialog.getPosSize()
            rect = self._screen_rect(dialog)
            offset_x = rect[0] - pos.X if rect is not None else 0
            offset_y = rect[1] - pos.Y if rect is not None else 0
        dialog.setPosSize(int(target.X - offset_x), int(target.Y - offset_y),
                          width, height, 15)

    def _dialog_owner_origin(self, dialog):
        if not sys.platform.startswith("win"):
            return None
        handle = self._get_handle(dialog)
        if not handle:
            return None
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            parent = user32.GetParent(wintypes.HWND(handle))
            if not parent:
                return Point(0, 0)
            origin = wintypes.POINT(0, 0)
            if user32.ClientToScreen(wintypes.HWND(parent), ctypes.byref(origin)):
                return Point(origin.x, origin.y)
        except Exception:
            pass
        return None

    def _window_rect_in_frame(self, window, frame):
        """Resolve lightweight VCL child positions against the top HWND.

        Writer's editor has no HWND or XAccessible; getPosSize is parent-relative.
        Walking the actual parent containers avoids inventing a screen origin.
        """
        try:
            root = frame.getContainerWindow()
            origin = self._origin_hwnd(root)
            native_origin = origin is not None
            if origin is None:
                origin = self._screen_origin(root)
            if origin is None:
                return None
            root_size = root.getPosSize()
            # VCL child coordinates start inside the container's insets. Its
            # getPosSize X/Y may be absolute, so use device insets, never X/Y.
            if native_origin:
                info = root.getInfo()
                origin = Point(origin.X + info.LeftInset, origin.Y + info.TopInset)
            # Frame.getComponentWindow() and XVclContainer.getWindows() can
            # expose distinct UNO wrappers for the same VCL window. In Writer,
            # the component is a direct child; match its unique rectangle when
            # interface identity differs, then descend through its own wrapper.
            if window == frame.getComponentWindow():
                p = window.getPosSize()
                signature = (p.X, p.Y, p.Width, p.Height)
                matches = 0
                for child in root.getWindows()[:96]:
                    r = child.getPosSize()
                    if (r.X, r.Y, r.Width, r.Height) == signature:
                        matches += 1
                if matches == 1 and p.Width > 0 and p.Height > 0:
                    return (origin.X + p.X, origin.Y + p.Y, p.Width, p.Height)
            queue = [(root, (origin.X, origin.Y, root_size.Width, root_size.Height))]
            index = 0
            while index < len(queue) and index < 96:
                node, rect = queue[index]
                index += 1
                if node == window:
                    return rect if rect[2] > 0 and rect[3] > 0 else None
                try:
                    children = node.getWindows()
                except Exception:
                    continue
                for child in children[:96 - len(queue)]:
                    try:
                        p = child.getPosSize()
                        if p.Width > 0 and p.Height > 0:
                            queue.append((child, (rect[0] + p.X, rect[1] + p.Y, p.Width, p.Height)))
                    except Exception:
                        pass
        except Exception:
            pass
        return None

    def _top_window_rect(self, obj):
        h = self._get_handle(obj)
        if not h:
            return None
        try:
            import ctypes
            from ctypes import wintypes
            u32 = ctypes.windll.user32
            GA_ROOT = 2
            u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            u32.GetAncestor.restype = wintypes.HWND
            root = u32.GetAncestor(wintypes.HWND(h), GA_ROOT)
            if not root:
                root = h
            r = wintypes.RECT()
            if u32.GetWindowRect(wintypes.HWND(root), ctypes.byref(r)):
                return (int(r.left), int(r.top),
                        int(r.right - r.left),
                        int(r.bottom - r.top))
        except:
            return None

    def _screen_rect(self, obj):
        if not obj:
            return None
        r = self._client_rect_hwnd(obj)
        if r:
            return r
        try:
            p = obj.getPosSize()
            o = self._screen_origin(obj)
            if o:
                return (int(o.X), int(o.Y), int(p.Width), int(p.Height))
        except:
            pass
        try:
            acc = obj.getAccessibleContext()
            o = acc.getLocationOnScreen()
            s = acc.getSize()
            return (int(o.X), int(o.Y), int(s.Width), int(s.Height))
        except:
            pass
        if sys.platform.startswith("win"):
            h = self._get_handle(obj)
            if h:
                try:
                    import ctypes
                    from ctypes import wintypes
                    r = wintypes.RECT()
                    if ctypes.windll.user32.GetWindowRect(
                            wintypes.HWND(h), ctypes.byref(r)):
                        return (int(r.left), int(r.top),
                                int(r.right - r.left),
                                int(r.bottom - r.top))
                except:
                    pass
        return None

    def _client_rect_hwnd(self, obj):
        if not sys.platform.startswith("win"):
            return None
        h = self._get_handle(obj)
        if not h:
            return None
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if not ctypes.windll.user32.GetClientRect(
                    wintypes.HWND(h), ctypes.byref(r)):
                return None

            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = PT(0, 0)
            if not ctypes.windll.user32.ClientToScreen(
                    wintypes.HWND(h), ctypes.byref(pt)):
                return None
            return (int(pt.x), int(pt.y),
                    int(r.right - r.left), int(r.bottom - r.top))
        except:
            return None

    def _line_h(self, ctrl):
        try:
            height = float(ctrl.getViewCursor().CharHeight or 12)
            zoom = float(ctrl.getViewSettings().ZoomValue) / 100
            if math.isfinite(height) and height > 0:
                return max(8, int(height * 96 / 72 * zoom))
        except Exception:
            pass
        return 20

    def _ensure_dialog(self):
        theme_name = self._resolved_theme_name()
        if self.dialog:
            if self._dialog_theme_name == theme_name:
                return
            self._destroy_dialog()
        lg = self._is_large()
        theme = THEMES[theme_name]
        BS = L_BTN if lg else N_BTN
        FH = L_FONT if lg else N_FONT
        CW = L_COMBO_W if lg else N_COMBO_W
        CH = L_COMBO_H if lg else N_COMBO_H
        DW = L_WIDTH if lg else N_WIDTH
        DH = L_HEIGHT if lg else N_HEIGHT
        YY = L_Y if lg else N_Y
        GAP = 2
        CSW = 30 if lg else 24
        PAD = 4

        smgr = self.ctx.ServiceManager
        model = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialogModel", self.ctx)
        model.Width = DW
        model.Height = DH
        model.BackgroundColor = theme["toolbar_bg"]
        model.Title = "MiniToolbar"
        try:
            model.Closeable = False
            model.Moveable = False
            model.Sizeable = False
        except:
            pass

        self.dialog = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialog", self.ctx)
        self.dialog.setModel(model)

        # Font combo
        cm = model.createInstance("com.sun.star.awt.UnoControlComboBoxModel")
        cm.Name = "FontCombo"
        cm.PositionX = PAD
        cm.PositionY = YY
        cm.Width = CW
        cm.Height = CH
        cm.FontHeight = FH
        cm.Border = 0
        cm.Dropdown = True
        cm.LineCount = 12
        cm.TabIndex = 0
        cm.Tabstop = True
        cm.StringItemList = tuple(self._get_fonts())
        try:
            cm.BackgroundColor = theme["input_bg"]
            cm.TextColor = theme["input_text"]
            cm.HelpText = self._tr("font_name")
        except:
            pass
        model.insertByName("FontCombo", cm)

        # Font Size combo
        csm = model.createInstance("com.sun.star.awt.UnoControlComboBoxModel")
        csm.Name = "SizeCombo"
        csm.PositionX = PAD + CW + GAP
        csm.PositionY = YY
        csm.Width = CSW
        csm.Height = CH
        csm.FontHeight = FH
        csm.Border = 0
        csm.Dropdown = True
        csm.LineCount = 12
        csm.TabIndex = 1
        csm.Tabstop = True
        csm.StringItemList = tuple(COMMON_SIZES)
        try:
            csm.BackgroundColor = theme["input_bg"]
            csm.TextColor = theme["input_text"]
            csm.HelpText = self._tr("font_size")
        except:
            pass
        model.insertByName("SizeCombo", csm)

        # Button definitions: (name, label, cmd_or_action, bold)
        # Labels remain as a fallback if the graphic provider is unavailable.
        btns = [
            ("Down", "A\u25BE", ".uno:Shrink", False),
            ("Up",   "A\u25B4", ".uno:Grow",   False),
            ("Bold", "B",       ".uno:Bold",   True),
            ("Ital", "I",       ".uno:Italic", False),
            ("Undr", "U",       ".uno:Underline", False),
            ("Strk", "S",       ".uno:Strikeout", False),
            ("Sup",  "x\u00B2", ".uno:SuperScript", False),
            ("Sub",  "x\u2082", ".uno:SubScript", False),
            ("Align", "|\u2261", "color:align", False),  # Proposta A: |≡
            ("Fcol", "A\u0332", "color:font",  False),
            ("Hlit", "ab",      "color:highlight", False),
            ("Clr",  "\u2715",  ".uno:ResetAttributes", False),
        ]
        x = PAD + CW + GAP + CSW + GAP
        for name, label, cmd, bold in btns:
            if name in ("Bold", "Align", "Fcol"):
                separator = model.createInstance("com.sun.star.awt.UnoControlFixedTextModel")
                separator.PositionX, separator.PositionY = x + 1, YY + 3
                separator.Width, separator.Height = 1, BS - 6
                separator.BackgroundColor = theme["border"]
                model.insertByName("Separator" + name, separator)
                x += 4
            self._add_btn(model, name, label, x, YY, BS, cmd, FH, bold)
            x += BS + 1
        model.Width = x - 1 + PAD

        tk = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", self.ctx)
        self.dialog.createPeer(tk, None)
        self._dialog_theme_name = theme_name
        self._style_button_peers(self.dialog, [item[0] for item in btns])

        # Font combo listeners
        cc = self.dialog.getControl("FontCombo")
        il = IL(lambda e: self._on_font_changed())
        self._lsnr.append(il)
        cc.addItemListener(il)
        al = AL(lambda e: self._on_font_changed())
        self._lsnr.append(al)
        cc.addActionListener(al)
        f_fl = FL(lambda e: self._on_font_changed())
        self._lsnr.append(f_fl)
        cc.addFocusListener(f_fl)
        cc.addKeyListener(self)

        # Font Size combo listeners
        sc = self.dialog.getControl("SizeCombo")
        sil = IL(lambda e: self._on_size_changed())
        self._lsnr.append(sil)
        sc.addItemListener(sil)
        sal = AL(lambda e: self._on_size_changed())
        self._lsnr.append(sal)
        sc.addActionListener(sal)
        s_fl = FL(lambda e: self._on_size_changed())
        self._lsnr.append(s_fl)
        sc.addFocusListener(s_fl)
        sc.addKeyListener(self)

        # Button commands mapping (for custom click detection via mousePressed+mouseReleased)
        for name, label, cmd, bold in btns:
            self._btn_commands[name] = cmd
        # NOTE: No addActionListener on buttons — clicks are handled
        # entirely via mousePressed/mouseReleased to prevent spurious
        # activations after dragging the toolbar.
        self._install_toolbar_drag(btns)
        for name, label, cmd, bold in btns:
            self._paint_button(name)

    def _install_toolbar_drag(self, btns):
        names = [name for name, label, cmd, bold in btns]
        self._drag_control_names = set(names)
        controls = [self.dialog]
        for name in names:
            try:
                c = self.dialog.getControl(name)
                if c:
                    controls.append(c)
            except:
                pass
        for c in controls:
            try:
                c.addMouseListener(self)
            except:
                pass
            try:
                c.addMouseMotionListener(self)
            except:
                pass
            try:
                c.addKeyListener(self)
            except:
                pass

            if c != self.dialog:
                try:
                    c.addFocusListener(self)
                except Exception:
                    pass

    @staticmethod
    def _read_format_values(source, names):
        """Read values in two UNO calls where supported, respecting mixed text."""
        try:
            values = dict(zip(names, source.getPropertyValues(names)))
        except Exception:
            values = {}
            for name in names:
                try:
                    values[name] = getattr(source, name)
                except Exception:
                    values[name] = None
        try:
            states = source.getPropertyStates(names)
        except Exception:
            states = []
            for name in names:
                try:
                    states.append(source.getPropertyState(name))
                except Exception:
                    states.append(None)
        for name, state in zip(names, states):
            if getattr(state, "value", state) in ("AMBIGUOUS_VALUE", 2):
                values[name] = None
        return values

    def _refresh_toolbar_state(self, ctrl):
        if not self.dialog:
            return
        try:
            values = self._read_format_values(ctrl.getViewCursor(), FORMAT_PROPERTIES)
            self._update_font_combo(ctrl, values)
            self._update_size_combo(ctrl, values)
            self._update_button_states(ctrl, values)
        except Exception:
            log(f"State refresh err: {traceback.format_exc()}")

    def _set_combo_value(self, name, text, help_key, mixed=False):
        previous = getattr(self, "_syncing_ui", False)
        self._syncing_ui = True
        try:
            cb = self.dialog.getControl(name)
            if not cb:
                return
            if not hasattr(self, "_combo_committed_text"):
                self._combo_committed_text = {}
            self._combo_committed_text[name] = text
            if cb.getText() != text:
                cb.setText(text)
            help_text = self._tr(help_key)
            if mixed:
                help_text += " — " + self._tr("mixed")
            model = cb.getModel()
            if model.HelpText != help_text:
                model.HelpText = help_text
        except Exception:
            pass
        finally:
            self._syncing_ui = previous

    def _update_font_combo(self, ctrl, values=None):
        if not self.dialog:
            return
        try:
            if values is None:
                values = self._read_format_values(ctrl.getViewCursor(), ("CharFontName",))
            name = values.get("CharFontName")
            self._set_combo_value("FontCombo", name or "", "font_name", not name)
        except Exception:
            pass

    def _get_fonts(self):
        try:
            ctrl = self._get_ctrl()
            if ctrl:
                try:
                    descs = ctrl.getFrame().getContainerWindow().getFontDescriptors()
                    names = sorted(set(d.Name for d in descs if d.Name))
                    if len(names) > 5:
                        return names
                except:
                    pass
        except:
            pass
        return COMMON_FONTS

    def _add_btn(self, model, name, label, x, y, size, cmd, fh, bold=False):
        theme = self._theme()
        btn = self._icon_model(model, name, label)
        btn.Name = name
        btn.PositionX = x
        btn.PositionY = y
        btn.Width = size
        btn.Height = size
        btn.TabIndex = 2 + len(self._button_visuals)
        btn.Tabstop = True
        btn.BackgroundColor = theme["button_bg"]
        self._set_model_values(btn, {"FontHeight": fh, "TextColor": theme["button_text"]})
        
        # Semiotics: format the button text using its respective character formatting
        try:
            if name == "Bold":
                btn.FontWeight = 150.0  # com.sun.star.awt.FontWeight.BOLD
            elif name == "Ital":
                from com.sun.star.awt.FontSlant import ITALIC
                btn.FontSlant = ITALIC
            elif name == "Undr":
                btn.FontUnderline = 1   # com.sun.star.awt.FontUnderline.SINGLE
            elif name == "Strk":
                btn.FontStrikeout = 1   # com.sun.star.awt.FontStrikeout.SINGLE
        except:
            pass
            
        tooltips = {
            "Down": "font_decrease",
            "Up": "font_increase",
            "Bold": "bold",
            "Ital": "italic",
            "Undr": "underline",
            "Strk": "strikeout",
            "Sup": "superscript",
            "Sub": "subscript",
            "Align": "alignment",
            "Fcol": "font_color",
            "Hlit": "highlight_color",
            "Clr": "clear_formatting",
        }
        try:
            tooltip_key = tooltips.get(name)
            btn.HelpText = self._tr(tooltip_key) if tooltip_key else ""
        except:
            pass
        model.insertByName(name, btn)
        if btn.supportsService("com.sun.star.awt.UnoControlImageControlModel"):
            self._image_button_names.add(name)
        self._button_visuals[name] = ("Lft" if name == "Align" else name, False, None)

    def _icon_model(self, container, icon, label):
        try:
            graphic = self._button_graphic("Lft" if icon == "Align" else icon)
            model = container.createInstance("com.sun.star.awt.UnoControlImageControlModel")
            model.Border, model.ScaleImage = 0, False
            model.Graphic = graphic
            return model
        except Exception:
            model = container.createInstance("com.sun.star.awt.UnoControlButtonModel")
            model.Label = label
            return model

    def _graphic(self, key, svg):
        """Load once per artwork/state, with bounded memory and no disk I/O."""
        if key not in self._graphic_cache:
            if self._graphic_provider is None:
                self._graphic_provider = self.ctx.ServiceManager.createInstanceWithContext(
                    "com.sun.star.graphic.GraphicProvider", self.ctx)
            stream = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.io.SequenceInputStream", self.ctx)
            stream.initialize((uno.ByteSequence(svg()),))
            prop = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
            prop.Name, prop.Value = "InputStream", stream
            try:
                graphic = self._graphic_provider.queryGraphic((prop,))
            finally:
                stream.closeInput()
            if graphic is None:
                raise ValueError("LibreOffice could not render the toolbar SVG")
            if len(self._graphic_cache) >= 96:
                self._graphic_cache.clear()
            self._graphic_cache[key] = graphic
        return self._graphic_cache[key]

    def _button_graphic(self, icon, active=False, marker=None, hover=False, focus=False):
        theme = self._theme()
        fx, fy = self._get_scale_factors()
        size = L_BTN if self._is_large() else N_BTN
        pixels = max(16, round(size * min(fx, fy)) - 4)
        fg = theme["active_text"] if active else theme["button_text"]
        bg = theme["active_bg"] if active else theme["hover_bg"] if hover else theme["button_bg"]
        outline = theme["focus"] if focus else None
        key = (icon, fg, bg, pixels, marker, outline)
        return self._graphic(key, lambda: _visuals.button_svg(icon, fg, bg, pixels, marker, outline))

    def _paint_button(self, name):
        if not self.dialog or name not in self._button_visuals:
            return
        icon, active, marker = self._button_visuals[name]
        try:
            model = self.dialog.getControl(name).getModel()
            graphic = self._button_graphic(icon, active, marker,
                name == self._hovered_button, name == self._focused_button)
            values = {"Graphic": graphic, "BackgroundColor": self._theme()["toolbar_bg"]}
            if name not in self._image_button_names:
                values["Label"] = ""
            self._set_model_values(model, values)
        except Exception:
            # Keep the native text button if SVG rendering is unavailable.
            log(f"Button artwork unavailable: {name}")

    @staticmethod
    def _style_button_peers(dialog, names):
        for name in names:
            try:
                peer = dialog.getControl(name).getPeer()
                peer.setProperty("NativeWidgetLook", False)
                peer.setProperty("Border", 0)
                peer.setProperty("AccessibleName", dialog.getControl(name).getModel().HelpText)
            except Exception:
                pass

    def _install_icon_action(self, control, action, paint):
        if control.getModel().supportsService("com.sun.star.awt.UnoControlImageControlModel"):
            listener = IconAction(action, paint)
            control.addMouseListener(listener)
            control.addKeyListener(listener)
            control.addFocusListener(listener)
        else:
            listener = AL(lambda event: action())
            control.addActionListener(listener)
        self._lsnr.append(listener)
        control.addKeyListener(self)

    def _on_btn_click(self, cmd):
        if cmd == "color:align":
            self._show_align_popup()
        elif cmd == "color:font":
            self._show_color_popup("font")
        elif cmd == "color:highlight":
            self._show_color_popup("highlight")
        else:
            self._dispatch_cmd(cmd)
            # Update to reflect any formatting changes (like size/bold/italic state) immediately
            ctrl = self._get_ctrl()
            if ctrl:
                self._refresh_toolbar_state(ctrl)

    def _update_button_states(self, ctrl, values=None):
        if not self.dialog:
            return
        if values is None:
            values = self._read_format_values(ctrl.getViewCursor(), FORMAT_PROPERTIES)
        theme = self._theme()
        posture = values.get("CharPosture")
        states = {
            "Bold": ("CharWeight", (values.get("CharWeight") or 0) > 110, "bold"),
            "Ital": ("CharPosture", getattr(posture, "value", posture) in ("ITALIC", "OBLIQUE"), "italic"),
            "Undr": ("CharUnderline", (values.get("CharUnderline") or 0) > 0, "underline"),
            "Strk": ("CharStrikeout", (values.get("CharStrikeout") or 0) > 0, "strikeout"),
            "Sup": ("CharEscapement", (values.get("CharEscapement") or 0) > 0, "superscript"),
            "Sub": ("CharEscapement", (values.get("CharEscapement") or 0) < 0, "subscript"),
        }
        for name, (prop, active, tip) in states.items():
            control = self.dialog.getControl(name)
            if control:
                mixed = values.get(prop) is None
                appearance = {"HelpText": self._tr(tip) + (" — " + self._tr("mixed") if mixed else "")}
                if name not in self._image_button_names:
                    appearance.update(BackgroundColor=theme["active_bg"] if active else theme["button_bg"],
                                      TextColor=theme["active_text"] if active else theme["button_text"])
                self._set_model_values(control.getModel(), appearance)
                self._button_visuals[name] = (name, active, None)
                self._paint_button(name)
        align = values.get("ParaAdjust")
        control = self.dialog.getControl("Align")
        if control:
            active = align in (1, 2, 3)
            if "Align" not in self._image_button_names:
                self._set_model_values(control.getModel(), {
                    "Label": {0: "|≡", 1: "≡|", 2: "|≡|", 3: " ≡ "}.get(align, "≡"),
                    "BackgroundColor": theme["active_bg"] if active else theme["button_bg"],
                    "TextColor": theme["active_text"] if active else theme["button_text"],
                })
            self._button_visuals["Align"] = ({0: "Lft", 1: "Rgt", 2: "Jst", 3: "Ctr"}.get(align, "Lft"), False, None)
            self._paint_button("Align")
        for name, prop in (("Fcol", "CharColor"), ("Hlit", "CharBackColor")):
            control = self.dialog.getControl(name)
            if not control:
                continue
            color = values.get(prop)
            automatic = color is None or color < 0
            if name == "Hlit":
                automatic = automatic or values.get("CharBackTransparent") is not False
                bg = theme["button_bg"] if automatic else color
                fg = theme["button_text"] if automatic else (0 if self._color_luminance(color) > 128 else 0xFFFFFF)
            else:
                fg = theme["button_text"] if automatic else color
                bg = theme["button_bg"] if automatic else theme["light_color_bg" if self._color_luminance(color) > 128 else "dark_color_bg"]
            if name not in self._image_button_names:
                self._set_model_values(control.getModel(), {"BackgroundColor": bg, "TextColor": fg})
            self._button_visuals[name] = (name, False, None if automatic else color)
            self._paint_button(name)

    @staticmethod
    def _set_model_values(model, values):
        for name, value in values.items():
            try:
                if getattr(model, name) != value:
                    setattr(model, name, value)
            except Exception:
                pass

    def _show_align_popup(self):
        self._hide_color_popup()
        self._ensure_align_popup()
        
        lg = self._is_large()
        BS = L_BTN if lg else N_BTN
        
        # 4 buttons horizontally
        pw = 8 + 4 * BS + 6
        ph = BS + 8

        # Position under Align button on main toolbar
        tb = self._dialog_screen_rect(self.dialog)
        fx, fy = self._get_scale_factors()
        scr_pw = int(pw * fx)
        scr_ph = int(ph * fy)

        btn = self.dialog.getControl("Align")
        if btn:
            btn_pos = btn.getPosSize()
            pop_x = tb[0] + btn_pos.X - (scr_pw - btn_pos.Width) // 2
        else:
            pop_x = tb[0]

        pop_y = tb[1] + tb[3] + 2

        pos = self._clamp(Point(pop_x, pop_y), self.last_frame,
                          scr_pw, scr_ph)
        pop_x, pop_y = pos.X, pos.Y

        self._position_dialog(self.align_popup, Point(pop_x, pop_y), scr_pw, scr_ph)
        self.align_popup.setVisible(True)
        self.align_popup.getControl("Lft").setFocus()

    def _apply_alignment(self, cmd):
        self._dispatch_cmd(cmd)
        self._hide_align_popup()
        ctrl = self._get_ctrl()
        if ctrl:
            self._update_button_states(ctrl)

    def _hide_align_popup(self, dispose=False):
        if hasattr(self, "align_popup") and self.align_popup:
            try:
                self.align_popup.setVisible(False)
                if dispose:
                    self.align_popup.dispose()
            except:
                pass
            if dispose:
                self.align_popup = None

    def _ensure_align_popup(self):
        if hasattr(self, "align_popup") and self.align_popup:
            return
        lg = self._is_large()
        theme = self._theme()
        BS = L_BTN if lg else N_BTN
        FH = L_FONT if lg else N_FONT
        
        # 4 buttons horizontally
        pw = 8 + 4 * BS + 6
        ph = BS + 8

        smgr = self.ctx.ServiceManager
        m = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialogModel", self.ctx)
        m.Width = pw
        m.Height = ph
        m.BackgroundColor = theme["toolbar_bg"]
        m.Title = "AlignPick"
        try:
            m.Closeable = False
            m.Moveable = False
            m.Sizeable = False
        except:
            pass

        popup = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialog", self.ctx)
        popup.setModel(m)

        # Match the main toolbar's rounded alignment glyphs.
        align_btns = [
            ("Lft", "|\u2261",  ".uno:LeftPara",   self._tr("align_left")),
            ("Ctr", " \u2261 ",  ".uno:CenterPara", self._tr("align_center")),
            ("Rgt", "\u2261|",  ".uno:RightPara",  self._tr("align_right")),
            ("Jst", "|\u2261|", ".uno:JustifyPara", self._tr("align_justify")),
        ]

        for i, (name, label, cmd, tooltip) in enumerate(align_btns):
            b = self._icon_model(m, name, label)
            b.Name = name
            b.PositionX = 4 + i * (BS + 2)
            b.PositionY = 4
            b.Width = BS
            b.Height = BS
            self._set_model_values(b, {"FontHeight": FH, "TextColor": theme["button_text"]})
            b.TabIndex, b.Tabstop = i, True
            b.BackgroundColor = theme["button_bg"]
            try:
                b.HelpText = tooltip
            except:
                pass
            m.insertByName(name, b)

        tk = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", self.ctx)
        popup.createPeer(tk, None)
        self._style_button_peers(popup, [item[0] for item in align_btns])

        for name, label, cmd, tooltip in align_btns:
            c = popup.getControl(name)
            def paint(hover, focus, c=c, name=name):
                self._set_model_values(c.getModel(), {"Graphic": self._button_graphic(name, hover=hover, focus=focus)})
            self._install_icon_action(c, lambda cmd=cmd: self._apply_alignment(cmd), paint)

        self.align_popup = popup
        fx, fy = self._get_scale_factors()
        scr_pw = int(pw * fx)
        scr_ph = int(ph * fy)
        self._remove_chrome("AlignPick", scr_pw, scr_ph)

    # ── Font change ─────────────────────────────────────────────────
    def _on_font_changed(self):
        if self._syncing_ui or self._busy:
            return False
        value = self.dialog.getControl("FontCombo").getText().strip()
        if not value:
            return False
        return self._apply_combo_property("FontCombo", "CharFontName", value)

    def _on_size_changed(self):
        if self._syncing_ui or self._busy:
            return False
        combo = self.dialog.getControl("SizeCombo")
        try:
            value = float(combo.getText().strip().replace(",", "."))
            if not math.isfinite(value) or not 1 <= value <= 999:
                raise ValueError("Font size outside supported range")
        except ValueError:
            previous = getattr(self, "_combo_committed_text", {}).get("SizeCombo", "")
            self._set_combo_value("SizeCombo", previous, "invalid_font_size")
            return False
        return self._apply_combo_property("SizeCombo", "CharHeight", value)

    def _apply_combo_property(self, combo_name, property_name, value):
        previous = self._busy
        try:
            ctrl = self._get_ctrl()
            if not ctrl:
                return False
            normalized = f"{value:g}" if isinstance(value, float) else value
            committed = getattr(self, "_combo_committed_text", {}).get(combo_name)
            if normalized == committed:
                return True
            sel, selected = self._get_text_selection(ctrl)
            if not selected:
                return False
            self._busy = True
            for i in range(sel.getCount()):
                part = sel.getByIndex(i)
                part.setPropertyValue(property_name, value)
            self._refresh_toolbar_state(ctrl)
            return True
        except Exception:
            log(f"Format err: {traceback.format_exc()}")
            return False
        finally:
            self._busy = previous

    def _update_size_combo(self, ctrl, values=None):
        if not self.dialog:
            return
        if values is None:
            values = self._read_format_values(ctrl.getViewCursor(), ("CharHeight",))
        size = values.get("CharHeight")
        valid = isinstance(size, (float, int)) and math.isfinite(size) and size > 0
        self._set_combo_value("SizeCombo", f"{size:g}" if valid else "", "font_size", not valid)

    def _show_color_popup(self, mode):
        self._hide_align_popup()
        self.color_mode = mode
        self._ensure_color_popup()
        reset = self.color_popup.getControl("ResetColor").getModel()
        reset.Label = self._tr("automatic_color" if mode == "font" else "no_highlight")
        reset.HelpText = reset.Label
        
        lg = self._is_large()
        sw = 11 if not lg else 14
        cols = CPOP_COLS
        rows = len(COLOR_PALETTE) // cols
        pw = 8 + cols * sw + (cols - 1) * 2
        ph = 8 + rows * (sw + 2) + sw + 4

        # Position below toolbar, centered dynamically under the respective button
        tb = self._dialog_screen_rect(self.dialog)
        fx, fy = self._get_scale_factors()
        scr_pw = int(pw * fx)
        scr_ph = int(ph * fy)
        
        btn_name = "Fcol" if mode == "font" else "Hlit"
        btn = self.dialog.getControl(btn_name)
        if btn:
            btn_pos = btn.getPosSize()
            pop_x = tb[0] + btn_pos.X - (scr_pw - btn_pos.Width) // 2
        else:
            pop_x = tb[0]
            
        pop_y = tb[1] + tb[3] + 2
        
        pos = self._clamp(Point(pop_x, pop_y), self.last_frame,
                          scr_pw, scr_ph)
        pop_x, pop_y = pos.X, pos.Y
            
        self._position_dialog(self.color_popup, Point(pop_x, pop_y), scr_pw, scr_ph)
        self.color_popup.setVisible(True)
        self.color_popup.getControl("ResetColor").setFocus()

    def _apply_color(self, color):
        previous = self._busy
        try:
            self._busy = True
            ctrl = self._get_ctrl()
            if not ctrl:
                return
            sel, selected = self._get_text_selection(ctrl)
            if not selected:
                return
            for i in range(sel.getCount()):
                part = sel.getByIndex(i)
                if self.color_mode == "font":
                    part.setPropertyValue("CharColor", color)
                else:
                    part.setPropertyValue("CharBackColor", color)
                    part.setPropertyValue("CharBackTransparent", color == -1)
            self._refresh_toolbar_state(ctrl)
        except Exception:
            log(f"Color err: {traceback.format_exc()}")
        finally:
            self._busy = previous
            self._hide_color_popup()

    def _hide_color_popup(self, dispose=False):
        if hasattr(self, "color_popup") and self.color_popup:
            try:
                self.color_popup.setVisible(False)
                if dispose:
                    self.color_popup.dispose()
            except:
                pass
            if dispose:
                self.color_popup = None

    def _ensure_color_popup(self):
        if hasattr(self, "color_popup") and self.color_popup:
            return
        lg = self._is_large()
        theme = self._theme()
        sw = 11 if not lg else 14
        cols = CPOP_COLS
        rows = len(COLOR_PALETTE) // cols
        pw = 8 + cols * sw + (cols - 1) * 2
        ph = 8 + rows * (sw + 2) + sw + 4

        smgr = self.ctx.ServiceManager
        m = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialogModel", self.ctx)
        m.Width = pw
        m.Height = ph
        m.BackgroundColor = theme["toolbar_bg"]
        m.Title = "ColorPick"
        try:
            m.Closeable = False
            m.Moveable = False
            m.Sizeable = False
        except:
            pass

        popup = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlDialog", self.ctx)
        popup.setModel(m)

        for i, color in enumerate(COLOR_PALETTE):
            row, col = divmod(i, cols)
            nm = f"c{i}"
            try:
                fx, fy = self._get_scale_factors()
                pixels = max(14, round(sw * min(fx, fy)) - 4)
                key = ("swatch", color, theme["border"], theme["toolbar_bg"], pixels)
                graphic = self._graphic(key, lambda color=color: _visuals.swatch_svg(
                    color, theme["border"], theme["toolbar_bg"], pixels))
                b = m.createInstance("com.sun.star.awt.UnoControlImageControlModel")
                b.Border, b.ScaleImage, b.Graphic = 0, False, graphic
                b.BackgroundColor = theme["toolbar_bg"]
            except Exception:
                b = m.createInstance("com.sun.star.awt.UnoControlButtonModel")
                b.Label, b.BackgroundColor = "", color
            b.Name = nm
            b.PositionX = 4 + col * (sw + 2)
            b.PositionY = 4 + row * (sw + 2)
            b.Width = sw
            b.Height = sw
            b.TabIndex = i + 1
            b.Tabstop = True
            try:
                b.HelpText = "#{:06X}".format(color)
            except:
                pass
            m.insertByName(nm, b)

        reset = m.createInstance("com.sun.star.awt.UnoControlButtonModel")
        reset.Name = "ResetColor"
        reset.Label = self._tr("automatic_color")
        reset.PositionX, reset.PositionY = 4, 7 + rows * (sw + 2)
        reset.Width, reset.Height = pw - 8, sw + 1
        reset.FontHeight = L_FONT if lg else N_FONT
        reset.TabIndex, reset.Tabstop = 0, True
        reset.BackgroundColor, reset.TextColor = theme["button_bg"], theme["button_text"]
        m.insertByName("ResetColor", reset)

        tk = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", self.ctx)
        popup.createPeer(tk, None)
        self._style_button_peers(popup, [f"c{i}" for i in range(len(COLOR_PALETTE))])

        reset_listener = AL(lambda e: self._apply_color(-1))
        self._lsnr.append(reset_listener)
        popup.getControl("ResetColor").addActionListener(reset_listener)
        popup.getControl("ResetColor").addKeyListener(self)
        for i, color in enumerate(COLOR_PALETTE):
            c = popup.getControl(f"c{i}")
            def paint(hover, focus, c=c, color=color):
                border = theme["focus"] if focus or hover else theme["border"]
                key = ("swatch", color, border, theme["toolbar_bg"], pixels)
                graphic = self._graphic(key, lambda: _visuals.swatch_svg(color, border, theme["toolbar_bg"], pixels))
                self._set_model_values(c.getModel(), {"Graphic": graphic})
            self._install_icon_action(c, lambda color=color: self._apply_color(color), paint)

        self.color_popup = popup
        fx, fy = self._get_scale_factors()
        scr_pw = int(pw * fx)
        scr_ph = int(ph * fy)
        self._remove_chrome("ColorPick", scr_pw, scr_ph)

    # ── Remove chrome (Win32) ───────────────────────────────────────
    def _remove_chrome(self, title, w, h):
        if not sys.platform.startswith("win"):
            return
        try:
            import ctypes
            from ctypes import wintypes
            u32 = ctypes.windll.user32
            pid = os.getpid()
            found = []
            CB = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

            def ep(hwnd, lp):
                ln = u32.GetWindowTextLengthW(hwnd)
                if ln <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(ln + 1)
                u32.GetWindowTextW(hwnd, buf, ln + 1)
                if buf.value != title:
                    return True
                p = wintypes.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
                if int(p.value) == pid:
                    found.append(hwnd)
                return True

            u32.EnumWindows(CB(ep), 0)
            RM = 0x00C00000 | 0x00080000 | 0x00040000 | 0x00020000 | 0x00010000
            FL = 0x0002 | 0x0004 | 0x0020
            for hwnd in found:
                st = u32.GetWindowLongW(hwnd, -16)
                ns = st & ~RM
                if ns != st:
                    u32.SetWindowLongW(hwnd, -16, ns)
                    u32.SetWindowPos(hwnd, 0, 0, 0, w, h, FL)
                # Clip the floating surface, leaving all native controls intact.
                gdi = ctypes.windll.gdi32
                gdi.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
                gdi.CreateRoundRectRgn.restype = wintypes.HANDLE
                u32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
                gdi.DeleteObject.argtypes = [wintypes.HANDLE]
                radius = max(12, min(24, h // 2))
                region = gdi.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius, radius)
                if region and not u32.SetWindowRgn(hwnd, region, True):
                    gdi.DeleteObject(region)
        except:
            pass

    # ── Command dispatch ────────────────────────────────────────────
    def _dispatch_cmd(self, cmd):
        previous = self._busy
        try:
            self._busy = True
            disp = getattr(self, "_dispatch_helper", None)
            if disp is None:
                disp = self.ctx.ServiceManager.createInstanceWithContext(
                    "com.sun.star.frame.DispatchHelper", self.ctx)
                self._dispatch_helper = disp
            ctrl = self._get_ctrl()
            if ctrl:
                disp.executeDispatch(ctrl.getFrame(), cmd, "", 0, ())
        except Exception:
            log(f"Cmd err {cmd}: {traceback.format_exc()}")
        finally:
            self._busy = previous

    def _hide(self):
        if self.dialog:
            self.dialog.setVisible(False)
        self._hide_color_popup()
        self._hide_align_popup()

    # ── XServiceInfo ────────────────────────────────────────────────
    def getImplementationName(self):
        return IMPLEMENTATION_NAME

    def supportsService(self, name):
        return name in SERVICE_NAMES

    def getSupportedServiceNames(self):
        return SERVICE_NAMES

    def disposing(self, event):
        source = event.Source
        for key, (ctrl, windows) in tuple(self.active_docs.items()):
            if source == ctrl or any(source == win for win in windows):
                self.active_docs.pop(key, None)
                self._detach_controller(ctrl, windows)
                if self._pending_selection_ctrl == ctrl:
                    self._pending_selection_ctrl = None
                try:
                    owns_dialog = self.last_frame and self.last_frame.getController() == ctrl
                except Exception:
                    owns_dialog = True
                if owns_dialog:
                    self._destroy_dialog()
                    self.last_frame = None
                    self._a11y_cache = None

def createInstance(ctx):
    global _ACTIVE_INSTANCE
    if _ACTIVE_INSTANCE is None:
        _ACTIVE_INSTANCE = MiniToolbarExtension(ctx)
    else:
        _ACTIVE_INSTANCE.ctx = ctx
    return _ACTIVE_INSTANCE


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(
    createInstance, IMPLEMENTATION_NAME, SERVICE_NAMES)
