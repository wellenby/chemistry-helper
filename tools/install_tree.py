#!/usr/bin/env python3
"""Stage a fresh Linux application tree for a package manager, without root."""

import argparse
import hashlib
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from chemistry import APP_ID  # noqa: E402
from chemistry.worker import SHA  # noqa: E402
from install import REQUIRED_MODULES  # noqa: E402


def install(prefix: Path) -> None:
    if not prefix.is_absolute() or prefix.is_symlink() or ".." in prefix.parts:
        raise ValueError("An absolute staging directory is required")
    if prefix.exists() and any(prefix.iterdir()):
        raise FileExistsError("Use a new, empty staging directory")
    app = prefix / "lib" / "chemistry-helper"
    share = prefix / "share"
    native = app / "chemistry" / "native"
    licenses = share / "licenses" / APP_ID
    binary = prefix / "bin" / "chemistry-helper"
    icon = ROOT / "assets" / "chemistry-helper.svg"
    entries = [
        (ROOT / "main.py", app / "main.py"),
        (ROOT / "LICENSE", licenses / "LICENSE"),
        (ROOT / "chemistry/native/NOTICE", licenses / "iphreeqc" / "NOTICE"),
        (icon, share / "icons/hicolor/scalable/apps" / f"{APP_ID}.svg"),
        (icon, app / "assets" / icon.name),
        (ROOT / "assets/style.css", app / "assets/style.css"),
    ]
    for suffix, folder in (("desktop", "applications"), ("metainfo.xml", "metainfo")):
        name = f"{APP_ID}.{suffix}"
        entries.append((ROOT / "data" / name, share / folder / name))
    for module in REQUIRED_MODULES + ["_build"]:
        name = f"{module}.py"
        entries.append((ROOT / "chemistry" / name, app / "chemistry" / name))
    for name in ("NOTICE", "minteq.v4.dat", *(item.name for item in SHA)):
        entries.append((ROOT / "chemistry/native" / name, native / name))
    for doc in (
        "database",
        "thermodynamics",
        "phases",
        "mixing",
        "stocks",
        "colors",
        "reagents",
        "salts",
        "preparation",
    ):
        entries.append((ROOT / "docs" / f"{doc}.md", app / "docs" / f"{doc}.md"))
    for source, dest in entries:
        if not stat.S_ISREG(source.lstat().st_mode):
            raise ValueError(f"Expected regular file {source.name}")
        if source in SHA:
            with source.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != SHA[source]:
                    raise ValueError(f"Invalid digest for {source.name}")
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
    for source, dest in entries:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as old, dest.open("xb") as new:
            shutil.copyfileobj(old, new)
        dest.chmod(0o644)
    binary.parent.mkdir(parents=True, exist_ok=True)
    with binary.open("x", encoding="utf-8") as handle:
        handle.write(
            "#!/usr/bin/python3 -I\n"
            "import runpy, sys\n"
            "from pathlib import Path\n"
            "sys.dont_write_bytecode = True\n"
            'root = Path(__file__).resolve().parents[1] / "lib" / "chemistry-helper"\n'
            "sys.path.insert(0, str(root))\n"
            'runpy.run_path(str(root / "main.py"), run_name="__main__")\n'
        )
    binary.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path, help="Absolute path in a clean staging tree")
    install(parser.parse_args().prefix)
