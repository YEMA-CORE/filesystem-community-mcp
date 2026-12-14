"""Read-only access to one folder explicitly selected by the operator."""
import os
import stat
from contextlib import contextmanager
from pathlib import PurePosixPath

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
MAX_BYTES = 65_536
MAX_ENTRIES = 2_000
MAX_DEPTH = 12
MAX_RESULTS = 100

def _visible(name):
    return bool(name) and not name.startswith(".")

class Workspace:
    def __init__(self, root):
        self._root = os.open(os.path.abspath(root), DIRECTORY)
        self._device = os.fstat(self._root).st_dev

    def close(self):
        os.close(self._root)

    def _parts(self, path):
        if path == ".":
            return ()
        p = PurePosixPath(path)
        if not p.parts or p.is_absolute() or len(p.parts) > MAX_DEPTH or not all(map(_visible, p.parts)):
            raise ValueError("Use a visible relative path inside the selected folder.")
        return p.parts

    @contextmanager
    def _directory(self, parts):
        fd = os.dup(self._root)
        try:
            for part in parts:
                child = os.open(part, DIRECTORY, dir_fd=fd)
                os.close(fd)
                fd = child
                if os.fstat(fd).st_dev != self._device:
                    raise ValueError("Mounted folders inside the selected folder are excluded.")
            yield fd
        except OSError:
            raise ValueError("Directory unavailable or not allowed.") from None
        finally:
            os.close(fd)

    def _entries(self, fd, budget):
        with os.scandir(fd) as entries:
            for entry in entries:
                if not budget[0]:
                    break
                budget[0] -= 1
                if not _visible(entry.name):
                    continue
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if info.st_dev != self._device:
                    continue
                if stat.S_ISDIR(info.st_mode):
                    yield entry.name, True
                elif stat.S_ISREG(info.st_mode):
                    yield entry.name, False

    def list_directory(self, path="."):
        with self._directory(self._parts(path)) as fd:
            items = sorted(name + ("/" if directory else "")
                           for name, directory in self._entries(fd, [MAX_ENTRIES]))
        return items[:MAX_RESULTS]

    def find_files(self, query, path="."):
        if not query.strip() or len(query) > 256:
            raise ValueError("Enter a filename substring up to 256 characters.")
        needle, budget, found = query.casefold(), [MAX_ENTRIES], []
        def visit(parts):
            with self._directory(parts) as fd:
                entries = sorted(self._entries(fd, budget))
            for name, directory in entries:
                if len(found) >= MAX_RESULTS:
                    return
                if directory:
                    if budget[0] and len(parts) < MAX_DEPTH:
                        visit((*parts, name))
                elif needle in name.casefold():
                    found.append("/".join((*parts, name)))
        visit(self._parts(path))
        return found

    def read_text(self, path, max_bytes=MAX_BYTES):
        if not 1 <= max_bytes <= MAX_BYTES:
            raise ValueError(f"max_bytes must be between 1 and {MAX_BYTES}.")
        parts = self._parts(path)
        if not parts:
            raise ValueError("Specify a file.")
        try:
            with self._directory(parts[:-1]) as parent:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                fd = os.open(parts[-1], flags, dir_fd=parent)
                with os.fdopen(fd, "rb") as file:
                    info = os.fstat(file.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_dev != self._device:
                        raise ValueError("Only regular files in the selected folder are allowed.")
                    data = file.read(max_bytes + 1)
                    if len(data) > max_bytes:
                        raise ValueError("File is larger than the allowed preview size.")
                    if b"\x00" in data:
                        raise ValueError("Binary files are not supported.")
                    return data.decode("utf-8")
        except (UnicodeDecodeError, OSError):
            raise ValueError("File unavailable, not allowed, or not UTF-8.") from None
