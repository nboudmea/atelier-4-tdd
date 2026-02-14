from __future__ import annotations

import os
import random
import shutil
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional

DEFAULT_NOUNS = [
    "lion",
    "tiger",
    "eagle",
    "panda",
    "fox",
    "wolf",
    "otter",
    "falcon",
    "orca",
    "bear",
    "dolphin",
    "sparrow",
    "rabbit",
    "koala",
    "moose",
    "camel",
    "gecko",
    "badger",
    "ibex",
    "yak",
]

DEFAULT_ADJECTIVES = [
    "brave",
    "calm",
    "swift",
    "bright",
    "gentle",
    "merry",
    "noble",
    "quiet",
    "rapid",
    "sunny",
    "bold",
    "clever",
    "fuzzy",
    "happy",
    "jolly",
    "lucky",
    "mighty",
    "proud",
    "silly",
    "witty",
]


class FileSystem:
    def listdir(self, directory: str) -> List[str]:
        raise NotImplementedError

    def exists(self, path: str) -> bool:
        raise NotImplementedError

    def isdir(self, path: str) -> bool:
        raise NotImplementedError

    def makedirs(self, path: str, exist_ok: bool = True) -> None:
        raise NotImplementedError

    def copy(self, source: str, destination_dir: str) -> None:
        raise NotImplementedError

    def move(self, source: str, destination_dir: str) -> None:
        raise NotImplementedError

    def remove(self, path: str) -> None:
        raise NotImplementedError


class DefaultFileSystem(FileSystem):
    def listdir(self, directory: str) -> List[str]:
        return os.listdir(directory)

    def exists(self, path: str) -> bool:
        return os.path.exists(path)

    def isdir(self, path: str) -> bool:
        return os.path.isdir(path)

    def makedirs(self, path: str, exist_ok: bool = True) -> None:
        os.makedirs(path, exist_ok=exist_ok)

    def copy(self, source: str, destination_dir: str) -> None:
        shutil.copy2(source, destination_dir)

    def move(self, source: str, destination_dir: str) -> None:
        shutil.move(source, destination_dir)

    def remove(self, path: str) -> None:
        if self.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)


@dataclass
class FileError:
    path: str
    error: str


class FileSelector:
    MAX_RANDOM_TRIES = 10

    def __init__(
        self,
        fs: Optional[FileSystem] = None,
        random_choice: Optional[Callable[[List[str]], str]] = None,
        nouns: Optional[List[str]] = None,
        adjectives: Optional[List[str]] = None,
    ) -> None:
        self._fs = fs or DefaultFileSystem()
        self._random_choice = random_choice or random.choice
        self._nouns = nouns or DEFAULT_NOUNS
        self._adjectives = adjectives or DEFAULT_ADJECTIVES
        self._selection: List[str] = []

    def list_entries(self, directory: str) -> List[str]:
        entries = self._fs.listdir(directory)
        return [os.path.join(directory, entry) for entry in entries]

    def select(self, entries: Iterable[str]) -> None:
        for entry in entries:
            if entry not in self._selection:
                self._selection.append(entry)

    def select_all(self, directory: str) -> None:
        self.select(self.list_entries(directory))

    def deselect(self, entries: Iterable[str]) -> None:
        to_remove = set(entries)
        self._selection = [entry for entry in self._selection if entry not in to_remove]

    def clear_selection(self) -> None:
        self._selection.clear()

    def get_selection(self) -> List[str]:
        return list(self._selection)

    def copy_selection(self, destination_dir: Optional[str] = None) -> List[FileError]:
        return self._apply_to_selection("copy", destination_dir)

    def move_selection(self, destination_dir: Optional[str] = None) -> List[FileError]:
        return self._apply_to_selection("move", destination_dir)

    def delete_selection(self) -> List[FileError]:
        return self._apply_to_selection("delete", None)

    def _apply_to_selection(
        self, operation: str, destination_dir: Optional[str]
    ) -> List[FileError]:
        if not self._selection:
            return []

        target_dir = None
        if operation in {"copy", "move"}:
            target_dir = self._resolve_destination(destination_dir)
            self._fs.makedirs(target_dir, exist_ok=True)

        failures: List[FileError] = []
        remaining: List[str] = []

        for entry in self._selection:
            try:
                if operation == "copy":
                    self._fs.copy(entry, target_dir)
                elif operation == "move":
                    self._fs.move(entry, target_dir)
                else:
                    self._fs.remove(entry)
            except Exception as exc:  # noqa: BLE001 - keep broad for error reporting
                failures.append(FileError(path=entry, error=str(exc)))
                remaining.append(entry)

        self._selection = remaining
        return failures

    def _resolve_destination(self, destination_dir: Optional[str]) -> str:
        if destination_dir:
            return destination_dir

        parent_dir = os.path.dirname(self._selection[0]) or "."
        last_name = None

        for _ in range(self.MAX_RANDOM_TRIES):
            name = self._generate_random_name()
            last_name = name
            candidate = os.path.join(parent_dir, name)
            if not self._fs.exists(candidate):
                return candidate

        if last_name is None:
            last_name = self._generate_random_name()

        counter = 1
        while True:
            candidate = os.path.join(parent_dir, f"{last_name}-{counter}")
            if not self._fs.exists(candidate):
                return candidate
            counter += 1

    def _generate_random_name(self) -> str:
        adjective = self._random_choice(self._adjectives)
        noun = self._random_choice(self._nouns)
        return f"{adjective}-{noun}"
