"""Install a just-built library in the development tree and bind its digest."""

import argparse
import hashlib
import os
import shutil
import tempfile
from pathlib import Path


def stage(source: Path, package: Path) -> None:
    if source.is_symlink() or not source.is_file():
        raise ValueError("A regular library file is required")
    native = package / "native"
    if native.is_symlink() or not native.is_dir():
        raise ValueError("Invalid native directory")
    with tempfile.TemporaryDirectory(dir=package) as directory:
        binary = Path(directory) / "engine.so"
        shutil.copyfile(source, binary)
        with binary.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                raise ValueError("Missing ELF header")
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        metadata = Path(directory) / "digest.py"
        metadata.write_text(f'ENGINE_SHA256 = "{digest}"\n', encoding="ascii")
        binary.chmod(0o644)
        metadata.chmod(0o644)
        # Interruption between these two atomic renames fails closed in worker.Engine.
        os.replace(binary, native / "libiphreeqc-3.9.0.so")
        os.replace(metadata, package / "_build.py")
    print(f"Installed IPhreeqc 3.9.0, SHA-256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    stage(parser.parse_args().library, Path(__file__).resolve().parents[1] / "chemistry")
