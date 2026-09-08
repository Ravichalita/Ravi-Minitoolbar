import os
import zipfile
import tempfile
from pathlib import Path

def main():
    base = Path(__file__).resolve().parent
    src_dir = base / "mini_toolbar_extension"
    dest_oxt = base / "MiniToolbar.oxt"
    
    print(f"Packaging '{src_dir}' into '{dest_oxt}'...")
    package(src_dir, dest_oxt)
    print("Packaging completed successfully!")


def package(src_dir, dest_oxt):
    src_dir, dest_oxt = Path(src_dir), Path(dest_oxt)
    for name in ("META-INF/manifest.xml", "description.xml", "pythonpath/MiniToolbarService.py",
                 "pythonpath/MiniToolbarGeometry.py", "pythonpath/MiniToolbarVisuals.py"):
        if not (src_dir / name).is_file():
            raise FileNotFoundError(src_dir / name)
    fd, temporary = tempfile.mkstemp(suffix=".oxt.tmp", dir=dest_oxt.parent)
    os.close(fd)
    try:
        _write_archive(src_dir, temporary)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError("Invalid extension archive")
        os.replace(temporary, dest_oxt)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    return dest_oxt


def _write_archive(src_dir, dest_oxt):
    
    with zipfile.ZipFile(dest_oxt, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(directory for directory in dirs if directory not in ("__pycache__", ".pytest_cache"))
            for file in sorted(files):
                if file.endswith((".pyc", ".pyo")):
                    continue
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, src_dir)
                
                # Force forward slashes for zip entries to comply with the ZIP standard
                # and prevent LibreOffice/ZipPackage from raising invalid name exceptions.
                zip_entry_name = rel_path.replace(os.sep, '/')
                
                zipf.write(abs_path, zip_entry_name)

if __name__ == "__main__":
    main()
