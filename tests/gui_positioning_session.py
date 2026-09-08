"""Manual GUI regression fixture; creates only an isolated temporary profile.

Run with LibreOffice Python. Creates a test Writer window for mouse/keyboard QA.
Create tests/.stop_positioning to finish; a fifteen-minute deadline also applies.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid
import uno

ROOT = Path(__file__).resolve().parents[1]
STOP = ROOT / 'tests/.stop_positioning'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zoom', type=int, choices=(75, 100, 150, 200), default=100)
    parser.add_argument('--inspect', action='store_true')
    parser.add_argument('--theme', choices=('dark', 'light'), default='dark')
    parser.add_argument('--large', action='store_true')
    args = parser.parse_args()
    runtime = Path(uno.__file__).resolve().parent
    temp_root = Path(tempfile.gettempdir()).resolve()
    root = Path(tempfile.mkdtemp(prefix='minitoolbar-gui-', dir=temp_root)).resolve()
    assert root.is_relative_to(temp_root) and root != temp_root
    profile = root / 'profile'
    bootstrap = '-env:UserInstallation=' + profile.as_uri()
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    office = desktop = doc = None
    if STOP.exists():
        STOP.unlink()
    try:
        install = subprocess.run([str(runtime / 'unopkg.com'), bootstrap, 'add',
            '--force', '--suppress-license', str(ROOT / 'MiniToolbar.oxt')],
            capture_output=True, text=True, timeout=45, creationflags=flags)
        assert install.returncode == 0, install.stdout + install.stderr
        config = profile / 'user/minitoolbar_config.json'
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps({'enabled': False, 'language': 'pt',
            'theme': args.theme, 'large': args.large}), encoding='utf-8')
        pipe = 'minitoolbar_gui_' + uuid.uuid4().hex
        env = os.environ.copy()
        env['MINITOOLBAR_DEBUG'] = '1'
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        office = subprocess.Popen([str(runtime / 'soffice.com'), bootstrap,
            '--nologo', '--nodefault', '--norestore', '--nofirststartwizard',
            '--accept=pipe,name=' + pipe + ';urp;StarOffice.ComponentContext'],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=flags, startupinfo=startup)
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        deadline = time.monotonic() + 25
        while True:
            try:
                ctx = resolver.resolve('uno:pipe,name=' + pipe + ';urp;StarOffice.ComponentContext')
                break
            except Exception:
                if time.monotonic() > deadline:
                    raise
                time.sleep(.1)
        desktop = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
        doc = desktop.loadComponentFromURL('private:factory/swriter', '_blank', 0, ())
        doc.setTitle('MiniToolbar Position QA')
        doc.Text.String = '\n'.join(
            f'Linha {i:02d}: selecione este texto para conferir a barra acima da selecao.' for i in range(1, 65))
        ctrl = doc.CurrentController
        ctrl.getViewSettings().ZoomValue = args.zoom
        toolbar = ctx.ServiceManager.createInstanceWithContext('org.ravic.minitoolbar.MiniToolbarExtension', ctx)
        toolbar.trigger('activate')
        frame = ctrl.getFrame()
        cursor = doc.Text.createTextCursor()
        cursor.goRight(15, True)
        ctrl.select(cursor)
        def inspect(win, depth=0):
            if depth > 5:
                return
            try:
                rect = win.getPosSize()
                data = [depth, [rect.X, rect.Y, rect.Width, rect.Height]]
                for name, fn in [('handle', lambda: win.getWindowHandle((), 1)),
                                 ('accessible', lambda: bool(win.queryInterface(uno.getTypeByName('com.sun.star.accessibility.XAccessible'))))]:
                    try:
                        data.append([name, fn()])
                    except Exception as error:
                        data.append([name, str(error)[:90]])
                print('WINDOW ' + json.dumps(data), flush=True)
                for child in win.getWindows():
                    inspect(child, depth + 1)
            except Exception:
                pass
        if args.inspect:
            print('VIEW ' + str(ctrl.getViewData()), flush=True)
            print('BORDER ' + str(ctrl.getBorder()), flush=True)
            inspect(frame.getContainerWindow())
            inspect(frame.getComponentWindow())
        print('READY ' + json.dumps({'pipe': pipe, 'profile': str(profile), 'title': doc.getTitle()}), flush=True)
        log_file = profile / 'user/minitoolbar.log'
        previous = ''
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline and not STOP.exists():
            if log_file.is_file():
                current = log_file.read_text(encoding='utf-8')
                if current != previous:
                    print(current[len(previous):], end='', flush=True)
                    previous = current
            time.sleep(.2)
    finally:
        if doc:
            doc.close(True)
        if desktop:
            desktop.terminate()
        if office:
            try:
                office.wait(timeout=8)
            except subprocess.TimeoutExpired:
                office.terminate()
                office.wait(timeout=5)
        assert root.is_relative_to(temp_root) and root.name.startswith('minitoolbar-gui-')
        shutil.rmtree(root, ignore_errors=True)
        if STOP.exists():
            STOP.unlink()


if __name__ == '__main__':
    main()
