import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import package_oxt


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='minitoolbar-package-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        assert self.root.is_relative_to(Path(tempfile.gettempdir()).resolve())
        self.src = self.root / 'extension'
        for name in ('META-INF/manifest.xml', 'description.xml', 'pythonpath/MiniToolbarService.py',
                     'pythonpath/MiniToolbarGeometry.py', 'pythonpath/MiniToolbarVisuals.py',
                     'pythonpath/__pycache__/bad.pyc'):
            file = self.src / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('test', encoding='utf-8')
        self.dest = self.root / 'MiniToolbar.oxt'

    def test_archive_contains_runtime_helpers_and_no_bytecode(self):
        package_oxt.package(self.src, self.dest)
        with zipfile.ZipFile(self.dest) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn('pythonpath/MiniToolbarGeometry.py', archive.namelist())
            self.assertTrue(all('\\' not in name and '__pycache__' not in name for name in archive.namelist()))

    def test_failed_build_preserves_previous_package(self):
        self.dest.write_bytes(b'previous valid package')
        with patch.object(package_oxt, '_write_archive', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                package_oxt.package(self.src, self.dest)
        self.assertEqual(self.dest.read_bytes(), b'previous valid package')
        self.assertFalse(list(self.root.glob('*.oxt.tmp')))

    def test_invalid_source_preserves_previous_package(self):
        self.dest.write_bytes(b'previous valid package')
        with self.assertRaises(FileNotFoundError):
            package_oxt.package(self.root / 'missing', self.dest)
        self.assertEqual(self.dest.read_bytes(), b'previous valid package')

    def test_missing_geometry_preserves_previous_package(self):
        self.dest.write_bytes(b'previous valid package')
        (self.src / 'pythonpath/MiniToolbarGeometry.py').unlink()
        with self.assertRaises(FileNotFoundError):
            package_oxt.package(self.src, self.dest)
        self.assertEqual(self.dest.read_bytes(), b'previous valid package')


if __name__ == '__main__':
    unittest.main()
