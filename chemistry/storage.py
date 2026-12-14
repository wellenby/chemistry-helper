"""Small independent JSON files for favorites and interface preferences."""

from __future__ import annotations

import fcntl
import json
import os
import re
import secrets
import stat
import time
from contextlib import contextmanager
from pathlib import Path

from . import APP_ID
from .i18n import local, tr

_MAX_BYTES = 65536
_KEY = re.compile(r"[a-z0-9-]{1,128}")


@contextmanager
def _directory(path: Path, *, writing=False):
    """Pin the app directory. Serialize read-modify-write, including across sessions."""
    if writing:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & stat.S_IWOTH:
            raise PermissionError
        if writing:
            # Do not let a stuck writer hang GTK indefinitely.
            deadline = time.monotonic() + 0.15
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.005)
        yield fd
    finally:
        os.close(fd)


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _read(directory: int, name: str, decode):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
    except FileNotFoundError:
        return None, None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_BYTES:
            raise OSError
        raw = stream.read(_MAX_BYTES + 1)
        if len(raw) > _MAX_BYTES:
            raise OSError
    try:
        data = decode(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields))
    except (ValueError, RecursionError) as exc:
        raise OSError(local("Файл повреждён", "Damaged file")) from exc
    return data, info


def _load(path, decode):
    try:
        with _directory(path) as directory:
            data, _ = _read(directory, path.name, decode)
            return data, False
    except FileNotFoundError:
        return None, False
    except OSError:
        return None, True


def _write(directory: int, name: str, data, previous) -> None:
    payload = json.dumps(data).encode("ascii")
    if len(payload) > _MAX_BYTES:
        raise OSError(tr("Слишком большой файл избранного"))
    pending = ".tmp-" + secrets.token_hex(16)
    fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if previous is None:
            # Never replace a file another writer created after our read.
            os.link(pending, name, src_dir_fd=directory, dst_dir_fd=directory)
        else:
            current = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if not os.path.samestat(previous, current) or previous.st_ctime_ns != current.st_ctime_ns:
                raise OSError(local("Файл изменился", "File changed on disk"))
            os.replace(pending, name, src_dir_fd=directory, dst_dir_fd=directory)
            pending = None
    finally:
        if pending is not None:
            os.unlink(pending, dir_fd=directory)
    os.fsync(directory)


def _default_language() -> str:
    """Follow the first supported language in the session's message preferences."""
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable, "").strip()
        if value:
            for locale in value.split(":"):
                language = re.split(r"[_@.\-]", locale.strip().lower(), maxsplit=1)[0]
                if language in {"ru", "en"}:
                    return language
                if language in {"c", "posix"}:
                    break
            break
    return "en"


class Preferences:
    """Persist only explicit changes. Never overwrite a damaged preferences file."""

    LANGUAGES = ("ru", "en")
    THEMES = ("system", "light", "dark")

    def __init__(self, path: Path | None = None):
        root = Path(os.environ.get("XDG_CONFIG_HOME", ""))
        if not root.is_absolute():
            root = Path.home() / ".config"
        self.path = path or root / APP_ID / "preferences.json"
        data, self.error = _load(self.path, self._decode)
        self.language, self.theme = data or (_default_language(), "system")

    @classmethod
    def _decode(cls, data):
        if not isinstance(data, dict) or set(data) != {"language", "theme"}:
            raise ValueError
        if data["language"] not in cls.LANGUAGES or data["theme"] not in cls.THEMES:
            raise ValueError
        return data["language"], data["theme"]

    def save(self, language: str, theme: str) -> None:
        if language not in self.LANGUAGES or theme not in self.THEMES:
            raise ValueError(local("Недопустимый язык или тема", "Invalid language or theme"))
        if self.error:
            raise OSError(local("Файл настроек повреждён", "The preferences file is damaged"))
        with _directory(self.path, writing=True) as directory:
            current, info = _read(directory, self.path.name, self._decode)
            # Preserve changes from other sessions for fields untouched in this window.
            data = {
                "language": current[0] if current and language == self.language else language,
                "theme": current[1] if current and theme == self.theme else theme,
            }
            _write(directory, self.path.name, data, info)
        self.language, self.theme = language, theme


class Favorites:
    def __init__(self, path: Path):
        self.path = path
        data, self.error = _load(path, self._decode)
        self.keys: list[str] = data or []

    @staticmethod
    def _decode(data):
        if not isinstance(data, list) or not all(isinstance(s, str) and _KEY.fullmatch(s) for s in data):
            raise ValueError
        return list(dict.fromkeys(data))

    def toggle(self, key: str) -> bool:
        if not isinstance(key, str) or not _KEY.fullmatch(key):
            raise ValueError(local("Недопустимый ключ", "Invalid key"))
        if self.error:
            raise OSError(tr("Не удалось прочитать файл избранного"))
        add = key not in self.keys
        with _directory(self.path, writing=True) as directory:
            current, info = _read(directory, self.path.name, self._decode)
            new = [item for item in current or [] if item != key]
            if add:
                new.insert(0, key)
            _write(directory, self.path.name, new, info)
        self.keys = new
        return add


def migrate_legacy() -> None:
    """Import validated 1.0.x files once if no new files exist. Never remove originals."""
    legacy = "io.github.chemistryhelper.ChemistryHelper"
    for variable, default, filename, check in (
        ("XDG_CONFIG_HOME", ".config", "preferences.json", Preferences._decode),
        ("XDG_DATA_HOME", ".local/share", "favorites.json", Favorites._decode),
    ):
        root = Path(os.environ.get(variable, ""))
        if not root.is_absolute():
            root = Path.home() / default
        previous = root / legacy / filename
        target = root / APP_ID / filename
        if os.path.lexists(target) or not os.path.lexists(previous):
            continue
        try:
            with _directory(previous) as directory:

                def validated(data, check=check):
                    check(data)
                    return data

                data, info = _read(directory, filename, validated)
                if info is None or info.st_uid != os.geteuid() or info.st_nlink != 1:
                    continue
            with _directory(target, writing=True) as directory:
                _write(directory, filename, data, None)
        except OSError:
            # Leave unreadable sources intact for manual recovery.
            continue
