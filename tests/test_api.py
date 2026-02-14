import os

from fastapi.testclient import TestClient

from app import create_app, get_selector
from file_selector import FileSelector


class FakeFileSystem:
    def __init__(self, files=None, dirs=None):
        self.files = {os.path.normpath(path) for path in (files or [])}
        self.dirs = {os.path.normpath(path) for path in (dirs or [])}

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
        raise NotImplementedError

    def move(self, source, destination_dir):
        raise NotImplementedError

    def remove(self, path):
        raise NotImplementedError


def test_entries_endpoint_lists_current_directory():
    fs = FakeFileSystem(files=["/data/a.txt"], dirs=["/data", "/data/sub"])
    selector = FileSelector(fs=fs)
    app = create_app()
    app.dependency_overrides[get_selector] = lambda: selector
    client = TestClient(app)

    response = client.get("/entries", params={"directory": "/data"})

    assert response.status_code == 200
    assert response.json() == {"entries": ["/data/a.txt", "/data/sub"]}
