"""Exercise the actual OXT Python loader without the test suite's sys.path."""
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import package_oxt
import uno


class ExtensionLoadingTests(unittest.TestCase):
    def test_extracted_oxt_loads_in_fresh_office_python(self):
        self._check_loader(False)

    def test_loader_ignores_unrelated_module_with_same_name(self):
        self._check_loader(True)

    def _check_loader(self, conflicting_module):
        with tempfile.TemporaryDirectory(prefix='minitoolbar-loader-') as directory:
            root = Path(directory).resolve()
            assert root.is_relative_to(Path(tempfile.gettempdir()).resolve())
            output = package_oxt.package(ROOT / 'mini_toolbar_extension', root / 'MiniToolbar.oxt')
            extracted = root / 'extensão with spaces'
            with zipfile.ZipFile(output) as archive:
                archive.extractall(extracted)
            code = '''
import sys, types
# Only LibreOffice's installed runtime is added, never the extension directory.
sys.path.insert(0, sys.argv[3])
import uno, pythonloader
if sys.argv[2] == "conflict":
    sys.modules["MiniToolbarGeometry"] = types.ModuleType("MiniToolbarGeometry")
original_path = tuple(sys.path)
loader = pythonloader.Loader(uno.getComponentContext())
component = loader.getModuleFromUrl(uno.systemPathToFileUrl(sys.argv[1]))
assert component.IMPLEMENTATION_NAME == "org.ravic.minitoolbar.MiniToolbarExtension"
assert component.clamp_position((-20, 100), (0, 0, 1000, 500), 528, 34) == (4, 100)
assert component.selection_anchor((0, 0, 10, 10), (30, 0, 10, 10)) == (0, 0, 40, 10)
assert tuple(sys.path) == original_path, "Component altered the shared Python import path"
assert component.g_ImplementationHelper is not None
assert component.clamp_position.__code__.co_filename == str(__import__("pathlib").Path(sys.argv[1]).with_name("MiniToolbarGeometry.py"))
print("Real UNO loader: OK")
'''
            # This LibreOffice build reports its python-core directory as
            # sys.executable, so use the actual launcher beside uno.py.
            executable = Path(uno.__file__).resolve().parent / 'python.exe'
            if not executable.is_file():
                executable = Path(sys.executable)
            result = subprocess.run([
                str(executable), '-I', '-c', code,
                str(extracted / 'pythonpath/MiniToolbarService.py'),
                'conflict' if conflicting_module else 'clean',
                str(Path(uno.__file__).resolve().parent),
            ], cwd=root, capture_output=True, text=True, timeout=25,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('Real UNO loader: OK', result.stdout)


if __name__ == '__main__':
    unittest.main()
