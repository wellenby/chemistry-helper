#!/usr/bin/python3
"""Install a private snapshot. The desktop entry selects the active version."""

import argparse
import fcntl
import hashlib
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    # Running --uninstall from a snapshot must not modify its fingerprint.
    sys.dont_write_bytecode = True

from chemistry import APP_ID

SOURCE = Path(__file__).resolve().parent
REQUIRED_MODULES = (
    "__init__ art calculators curve english_data english_ui equations i18n lab mixing "
    "model optics phases picker preparation reagents salts scene stocks storage thermo "
    "widgets window worker"
).split()


def desktop(folder: Path, checksum: str) -> bytes:
    # Exec has two escaping layers, the quoted argument and the key file.
    base = str(folder)
    if not base.isprintable():
        raise ValueError("Недопустимый путь к каталогу данных.")
    quoted = re.sub(r'(["`$\\])', r"\\\1", base).replace("%", "%%")
    exe = quoted.replace("\\", "\\\\")
    icon = base.replace("\\", "\\\\")
    return f"""[Desktop Entry]
Type=Application
Name=Chemistry Helper
Comment=Explore acids, bases and salts
Comment[ru]=Справочник по кислотам, основаниям и солям
Exec=/usr/bin/python3 -B "{exe}/main.py"
Icon={icon}/assets/chemistry-helper.svg
Terminal=false
Categories=Education;Chemistry;
Keywords=Chemistry;Acids;Bases;Salts;pH;
Keywords[ru]=Химия;Кислоты;Основания;Соли;pH;
X-ChemistryHelper-Release={folder.name} {checksum}
""".encode()


def _open_file(path: Path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError(f"Ожидался обычный файл. Проверьте {path}")
    return os.fdopen(fd, "rb")


def fingerprint(folder: Path) -> str:
    """Keep 1.0.1's digest format but never silently skip unreadable directories."""
    digest = hashlib.sha256()
    if folder.is_symlink() or not folder.is_dir():
        return ""
    directories = [folder]
    files = []
    while directories:
        for path in directories.pop().iterdir():
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                directories.append(path)
            elif not stat.S_ISREG(mode):
                return ""
            files.append(path)
    for path in sorted(files):
        digest.update(os.fsencode(path.relative_to(folder)) + b"\0")
        if stat.S_ISDIR(path.lstat().st_mode):
            digest.update(b"D")
        else:
            with _open_file(path) as stream:
                digest.update(b"F" + hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


def previous(entry: Path) -> tuple[Path, str] | None:
    try:
        with _open_file(entry) as stream:
            raw = stream.read(65536)
    except FileNotFoundError:
        return None
    pattern = rf"\nX-ChemistryHelper-Release=({re.escape(APP_ID)}-[a-z0-9_]+) ([0-9a-f]{{64}})\n\Z"
    match = re.search(pattern.encode(), raw)
    if len(raw) < 65536 and match:
        folder = entry.parent.parent / match[1].decode()
        checksum = match[2].decode()
        if raw == desktop(folder, checksum):
            return folder, checksum
    raise ValueError(f"Ярлык уже существует и не принадлежит установщику или изменён. Сохранён {entry}")


def _snapshot(folder: Path) -> None:
    """Copy runtime files only. Reject a partial build before switching launchers."""
    for name in ("assets", "chemistry", "chemistry/native", "docs"):
        if not stat.S_ISDIR((SOURCE / name).lstat().st_mode):
            raise ValueError(f"Ожидался каталог. Проверьте {name}")
        (folder / name).mkdir(mode=0o700)

    from chemistry.worker import SHA

    files = {
        Path("main.py"),
        Path("install.py"),
        Path("LICENSE"),
        Path("assets/chemistry-helper.svg"),
        Path("assets/style.css"),
        Path("chemistry/native/NOTICE"),
        Path("chemistry/native/minteq.v4.dat"),
        *(Path("chemistry/native") / path.name for path in SHA),
        *(Path("chemistry") / f"{module}.py" for module in REQUIRED_MODULES),
    }
    for name, ext in (("chemistry", ".py"), ("docs", ".md")):
        files.update(p.relative_to(SOURCE) for p in (SOURCE / name).iterdir() if p.suffix == ext)
    for rel in sorted(files):
        with _open_file(SOURCE / rel) as source, (folder / rel).open("xb") as target:
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
    for path, expected in SHA.items():
        with (folder / "chemistry/native" / path.name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Контрольная сумма не совпала. Проверьте {path.name}")
    for name in ("assets", "chemistry/native", "chemistry", "docs", ".", ".."):
        fd = os.open(folder / name, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def publish(entry: Path, old: tuple[Path, str] | None) -> None:
    folder = Path(tempfile.mkdtemp(prefix=APP_ID + "-", dir=entry.parent.parent))
    pending = None
    try:
        _snapshot(folder)
        checksum = fingerprint(folder)
        if not checksum:
            raise ValueError("В составе программы обнаружена ссылка или специальный файл.")
        with tempfile.NamedTemporaryFile(dir=entry.parent, delete=False) as tmp:
            pending = Path(tmp.name)
            tmp.write(desktop(folder, checksum))
            tmp.flush()
            os.fsync(tmp.fileno())
        if old is not None:
            if previous(entry) != old:
                raise ValueError(f"Во время установки изменён ярлык {entry}")
            pending.replace(entry)
            pending = None
        else:
            os.link(pending, entry)  # Atomic create without overwriting another launcher.
    except Exception:
        shutil.rmtree(folder)
        raise
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Установка Chemistry Helper для текущего пользователя.")
    parser.add_argument("--uninstall", action="store_true", help="удалить программу, сохранив настройки")
    remove = parser.parse_args().uninstall
    if os.geteuid() == 0:
        raise ValueError("Запустите установщик от обычного пользователя без sudo.")
    data = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not data.is_absolute():
        data = Path.home() / ".local/share"
    apps = data / "applications"
    entry = apps / f"{APP_ID}.desktop"
    if remove and not apps.exists():
        print("Приложение не установлено.")
        return
    apps.mkdir(parents=True, exist_ok=True)
    lock = os.open(apps, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(lock)
        if info.st_uid != os.geteuid() or info.st_mode & stat.S_IWOTH:
            raise PermissionError(f"Небезопасные права на каталог {apps}")
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = previous(entry)
        if remove:
            if not old:
                print("Приложение не установлено.")
                return
            entry.unlink()
            print("Ярлык Chemistry Helper удалён.")
        else:
            publish(entry, old)
            print("Chemistry Helper добавлен в меню приложений.")
        os.fsync(lock)
        if old and os.path.lexists(old[0]):
            folder, checksum = old
            try:
                unchanged = fingerprint(folder) == checksum
            except (OSError, ValueError):
                unchanged = False
            if unchanged:
                shutil.rmtree(folder)
            else:
                print(f"Обнаружены изменения. Старая папка сохранена в {folder}")
    finally:
        os.close(lock)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        sys.exit(f"Ошибка установки или удаления. {error}")
