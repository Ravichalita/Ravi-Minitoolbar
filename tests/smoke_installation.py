"""Install the actual OXT and activate its UNO service in an isolated profile.

Run with LibreOffice/program/python.exe tests/smoke_installation.py.
Only the unique temporary test profile is modified and removed.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import uuid

import uno
import unohelper
from com.sun.star.awt import XCallback

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = 'org.ravic.minitoolbar.extension'
IMPLEMENTATION = 'org.ravic.minitoolbar.MiniToolbarExtension'


class QueueReady(unohelper.Base, XCallback):
    def __init__(self):
        self.ready = threading.Event()

    def notify(self, data):
        self.ready.set()


def main():
    runtime = Path(uno.__file__).resolve().parent
    temp_root = Path(tempfile.gettempdir()).resolve()
    root = Path(tempfile.mkdtemp(prefix='minitoolbar-install-', dir=temp_root)).resolve()
    assert root.is_relative_to(temp_root) and root != temp_root
    profile = root / 'profile'
    bootstrap = '-env:UserInstallation=' + profile.as_uri()
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    office, desktop, doc, toolbar = None, None, None, None
    try:
        def unopkg(*args):
            result = subprocess.run([str(runtime / 'unopkg.com'), bootstrap, *args],
                                    capture_output=True, text=True, timeout=45, creationflags=flags)
            assert result.returncode == 0, result.stdout + result.stderr
            return result.stdout + result.stderr
        unopkg('add', '--force', '--suppress-license', str(ROOT / 'MiniToolbar.oxt'))
        listing = unopkg('list', IDENTIFIER)
        assert IDENTIFIER in listing, listing
        print('PASS: OXT installation and extension registration', flush=True)

        pipe = 'minitoolbar_install_' + uuid.uuid4().hex
        office = subprocess.Popen([
            str(runtime / 'soffice.com'), bootstrap, '--headless', '--nologo',
            '--nodefault', '--norestore', '--nofirststartwizard',
            '--accept=pipe,name=' + pipe + ';urp;StarOffice.ComponentContext',
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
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
                time.sleep(.1)
        smgr = ctx.ServiceManager
        desktop = smgr.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
        doc = desktop.loadComponentFromURL('private:factory/swriter', '_blank', 0, ())
        toolbar = smgr.createInstanceWithContext(IMPLEMENTATION, ctx)
        assert toolbar is not None, 'Installed component was not instantiated'
        assert toolbar.getImplementationName() == IMPLEMENTATION
        toolbar.trigger('activate')
        doc.Text.String = 'Installed extension selection check'
        cursor = doc.Text.createTextCursor()
        cursor.gotoStart(False)
        cursor.goRight(9, True)
        doc.CurrentController.select(cursor)
        marker = QueueReady()
        callback = smgr.createInstanceWithContext('com.sun.star.awt.AsyncCallback', ctx)
        callback.addCallback(marker, None)
        assert marker.ready.wait(5), 'LibreOffice UI queue did not respond'
        log_file = profile / 'user/minitoolbar.log'
        assert log_file.is_file(), 'Installed extension did not initialize'
        log = log_file.read_text(encoding='utf-8')
        assert 'err:' not in log.lower() and 'traceback' not in log.lower(), log
        print('PASS: installed UNO service activation and selection handling', flush=True)
        toolbar.trigger('activate')
        toolbar = None
    finally:
        if doc:
            try:
                doc.close(True)
            except Exception:
                pass
        if desktop:
            try:
                desktop.terminate()
            except Exception:
                pass
        if office:
            try:
                office.wait(timeout=8)
            except subprocess.TimeoutExpired:
                office.terminate()
                office.wait(timeout=5)
        assert root.is_relative_to(temp_root) and root.name.startswith('minitoolbar-install-')
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
