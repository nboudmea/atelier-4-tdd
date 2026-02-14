import os

import pytest

from file_selector import FileError, FileSelector


class FakeFileSystem:
    def __init__(self, files=None, dirs=None, errors=None):
        self.files = {os.path.normpath(path) for path in (files or [])}
        self.dirs = {os.path.normpath(path) for path in (dirs or [])}
        self.errors = errors or {}

    def listdir(self, directory):
        directory = os.path.normpath(directory)
        if directory not in self.dirs:
            raise FileNotFoundError(directory)
        entries = set()
        for path in self.files | self.dirs:
            if os.path.dirname(path) == directory:
                entries.add(os.path.basename(path))
        return sorted(entries)

    def exists(self, path):
        path = os.path.normpath(path)
        return path in self.files or path in self.dirs

    def isdir(self, path):
        path = os.path.normpath(path)
        return path in self.dirs

    def makedirs(self, path, exist_ok=True):
        path = os.path.normpath(path)
        if path in self.dirs and not exist_ok:
            raise FileExistsError(path)
        self.dirs.add(path)

    def copy(self, source, destination_dir):
        source = os.path.normpath(source)
        destination_dir = os.path.normpath(destination_dir)
        self._raise_if_error("copy", source)
        if source not in self.files:
            raise FileNotFoundError(source)
        self.dirs.add(destination_dir)
        dest_path = os.path.join(destination_dir, os.path.basename(source))
        self.files.add(os.path.normpath(dest_path))

    def move(self, source, destination_dir):
        source = os.path.normpath(source)
        destination_dir = os.path.normpath(destination_dir)
        self._raise_if_error("move", source)
        if source not in self.files:
            raise FileNotFoundError(source)
        self.dirs.add(destination_dir)
        dest_path = os.path.join(destination_dir, os.path.basename(source))
        self.files.remove(source)
        self.files.add(os.path.normpath(dest_path))

    def remove(self, path):
        path = os.path.normpath(path)
        self._raise_if_error("delete", path)
        if path in self.files:
            self.files.remove(path)
            return
        if path in self.dirs:
            self.dirs.remove(path)
            self.files = {f for f in self.files if not f.startswith(path + os.sep)}
            self.dirs = {d for d in self.dirs if not d.startswith(path + os.sep)}
            return
        raise FileNotFoundError(path)

    def _raise_if_error(self, operation, path):
        exc = self.errors.get((operation, os.path.normpath(path)))
        if exc:
            raise exc


def test_list_entries_and_select_all():
    fs = FakeFileSystem(
        files=["/tmp/a.txt", "/tmp/b.txt"],
        dirs=["/tmp", "/tmp/sub"],
    )
    selector = FileSelector(fs=fs)

    entries = selector.list_entries("/tmp")

    assert set(entries) == {"/tmp/a.txt", "/tmp/b.txt", "/tmp/sub"}

    selector.select_all("/tmp")
    assert set(selector.get_selection()) == set(entries)


def test_copy_selection_generates_destination():
    fs = FakeFileSystem(files=["/tmp/a.txt", "/tmp/b.txt"], dirs=["/tmp"])
    selector = FileSelector(
        fs=fs,
        random_choice=lambda seq: seq[0],
        nouns=["lion"],
        adjectives=["brave"],
    )
    selector.select(["/tmp/a.txt", "/tmp/b.txt"])

    selector.copy_selection()

    assert selector.get_selection() == []
    assert fs.exists("/tmp/brave-lion")
    assert fs.exists("/tmp/brave-lion/a.txt")
    assert fs.exists("/tmp/brave-lion/b.txt")


def test_copy_selection_retries_and_suffixes_after_ten_attempts():
    fs = FakeFileSystem(
        files=["/tmp/a.txt"],
        dirs=["/tmp", "/tmp/brave-lion"],
    )
    selector = FileSelector(
        fs=fs,
        random_choice=lambda seq: seq[0],
        nouns=["lion"],
        adjectives=["brave"],
    )
    selector.select(["/tmp/a.txt"])

    failures = selector.copy_selection()

    assert failures == []
    assert fs.exists("/tmp/brave-lion-1")
    assert fs.exists("/tmp/brave-lion-1/a.txt")


def test_move_selection_moves_files():
    fs = FakeFileSystem(files=["/tmp/a.txt"], dirs=["/tmp", "/tmp/dest"])
    selector = FileSelector(fs=fs)
    selector.select(["/tmp/a.txt"])

    selector.move_selection("/tmp/dest")

    assert selector.get_selection() == []
    assert not fs.exists("/tmp/a.txt")
    assert fs.exists("/tmp/dest/a.txt")


def test_copy_selection_keeps_failures_selected():
    errors = {("copy", "/tmp/b.txt"): PermissionError("denied")}
    fs = FakeFileSystem(
        files=["/tmp/a.txt", "/tmp/b.txt"],
        dirs=["/tmp"],
        errors=errors,
    )
    selector = FileSelector(fs=fs)
    selector.select(["/tmp/a.txt", "/tmp/b.txt"])

    failures = selector.copy_selection("/tmp/dest")

    assert failures == [FileError(path="/tmp/b.txt", error="denied")]
    assert selector.get_selection() == ["/tmp/b.txt"]
    assert fs.exists("/tmp/dest/a.txt")


def test_delete_selection_deletes_files():
    fs = FakeFileSystem(files=["/tmp/a.txt"], dirs=["/tmp"])
    selector = FileSelector(fs=fs)
    selector.select(["/tmp/a.txt"])

    selector.delete_selection()

    assert selector.get_selection() == []
    assert not fs.exists("/tmp/a.txt")


def test_delete_selection_keeps_failures_selected():
    errors = {("delete", "/tmp/b.txt"): PermissionError("denied")}
    fs = FakeFileSystem(
        files=["/tmp/a.txt", "/tmp/b.txt"],
        dirs=["/tmp"],
        errors=errors,
    )
    selector = FileSelector(fs=fs)
    selector.select(["/tmp/a.txt", "/tmp/b.txt"])

    failures = selector.delete_selection()

    assert failures == [FileError(path="/tmp/b.txt", error="denied")]
    assert selector.get_selection() == ["/tmp/b.txt"]
    assert not fs.exists("/tmp/a.txt")
