import os

from fastapi.testclient import TestClient

from app import create_app, get_selector
from file_selector import FileSelector


class FakeFileSystem:
    def __init__(self, files=None, dirs=None, errors=None):
        self.files = {os.path.normpath(path) for path in (files or [])}
        self.dirs = {os.path.normpath(path) for path in (dirs or [])}
        self.errors = errors or {}

    def listdir(self, directory):
        directory = os.path.normpath(directory)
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
        self.dirs.add(os.path.normpath(path))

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
        raise NotImplementedError

    def remove(self, path):
        raise NotImplementedError

    def _raise_if_error(self, operation, path):
        exc = self.errors.get((operation, os.path.normpath(path)))
        if exc:
            raise exc


def test_entries_endpoint_lists_current_directory():
    fs = FakeFileSystem(files=["/data/a.txt"], dirs=["/data", "/data/sub"])
    selector = FileSelector(fs=fs)
    app = create_app()
    app.dependency_overrides[get_selector] = lambda: selector
    client = TestClient(app)

    response = client.get("/entries", params={"directory": "/data"})

    assert response.status_code == 200
    assert response.json() == {"entries": ["/data/a.txt", "/data/sub"]}


def test_select_entries_and_get_selection():
    fs = FakeFileSystem(files=["/data/a.txt", "/data/b.txt"], dirs=["/data"])
    selector = FileSelector(fs=fs)
    app = create_app()
    app.dependency_overrides[get_selector] = lambda: selector
    client = TestClient(app)

    response = client.post(
        "/select",
        json={"entries": ["/data/a.txt", "/data/b.txt"]},
    )

    assert response.status_code == 200
    assert response.json() == {"selection": ["/data/a.txt", "/data/b.txt"]}

    selection_response = client.get("/selection")

    assert selection_response.status_code == 200
    assert selection_response.json() == {
        "selection": ["/data/a.txt", "/data/b.txt"]
    }


def test_copy_selection_success():
    fs = FakeFileSystem(files=["/data/a.txt"], dirs=["/data", "/dest"])
    selector = FileSelector(fs=fs)
    app = create_app()
    app.dependency_overrides[get_selector] = lambda: selector
    client = TestClient(app)

    client.post("/select", json={"entries": ["/data/a.txt"]})
    response = client.post("/copy", json={"destination_dir": "/dest"})

    assert response.status_code == 200
    assert response.json() == {"failures": [], "selection": []}
    assert fs.exists("/dest/a.txt")


def test_copy_selection_reports_failures():
    errors = {("copy", "/data/b.txt"): PermissionError("denied")}
    fs = FakeFileSystem(
        files=["/data/a.txt", "/data/b.txt"],
        dirs=["/data", "/dest"],
        errors=errors,
    )
    selector = FileSelector(fs=fs)
    app = create_app()
    app.dependency_overrides[get_selector] = lambda: selector
    client = TestClient(app)

    client.post("/select", json={"entries": ["/data/a.txt", "/data/b.txt"]})
    response = client.post("/copy", json={"destination_dir": "/dest"})

    assert response.status_code == 200
    assert response.json() == {
        "failures": [{"path": "/data/b.txt", "error": "denied"}],
        "selection": ["/data/b.txt"],
    }
    assert fs.exists("/dest/a.txt")
