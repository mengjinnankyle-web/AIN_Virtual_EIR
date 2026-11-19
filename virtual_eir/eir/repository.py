"""Where ventures are stored.

The UI only talks to the `VentureRepository` interface, so the storage can change
(in-memory demo → JSON files → the instructor's database) without touching any page.
"""
from __future__ import annotations

import json
from functools import wraps
from threading import RLock
from pathlib import Path
from typing import Protocol

from .migrate import upgrade
from .models import Venture
from .serde import from_dict, to_dict


_WRITE_LOCK = RLock()


def _serialized(method):
    """Serialize local server sessions so deletion cannot race a stale save."""
    @wraps(method)
    def call(*args, **kwargs):
        with _WRITE_LOCK:
            return method(*args, **kwargs)
    return call


class VentureRepository(Protocol):
    def list(self) -> list[Venture]: ...
    def get(self, venture_id: str) -> Venture: ...
    def save(self, venture: Venture) -> None: ...
    def delete(self, venture_id: str) -> None: ...


class InMemoryRepository:
    """Prototype storage: lives for one browser session. Objects are edited in place."""

    def __init__(self, ventures: list[Venture]):
        self._items = {v.id: upgrade(v) for v in ventures}
        self._deleted: set[str] = set()

    def list(self) -> list[Venture]:
        return list(self._items.values())

    def get(self, venture_id: str) -> Venture:
        return self._items[venture_id]

    @_serialized
    def save(self, venture: Venture) -> None:
        if venture.id in self._deleted:
            raise KeyError("This project has been deleted")
        self._items[venture.id] = venture

    @_serialized
    def delete(self, venture_id: str) -> None:
        self._deleted.add(venture_id)
        self._items.pop(venture_id, None)


class JsonFileRepository:
    """One JSON file per venture — ventures never share a file (project isolation)."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, venture_id: str) -> Path:
        if not venture_id or Path(venture_id).name != venture_id or venture_id in (".", ".."):
            raise ValueError("Invalid project ID")
        return self.root / f"{venture_id}.json"

    def _deleted(self, venture_id: str) -> Path:
        return self._path(venture_id).with_suffix(".deleted")

    @_serialized
    def initialize(self, ventures: list[Venture]) -> None:
        marker = self.root / ".initialized"
        if marker.exists():
            return
        if not self.list() and not any(self.root.glob("*.deleted")):
            for v in ventures:
                self.save(v)
        marker.touch()

    @_serialized
    def delete(self, venture_id: str) -> None:
        # A tombstone blocks a stale session from recreating the deleted record.
        self._deleted(venture_id).touch()
        self._path(venture_id).unlink(missing_ok=True)

    def list(self) -> list[Venture]:
        records = []
        for p in sorted(self.root.glob("*.json")):
            try:
                records.append(self.get(p.stem))
            except KeyError:
                pass  # another session deleted it between listing and reading
        return records

    def get(self, venture_id: str) -> Venture:
        if self._deleted(venture_id).exists():
            raise KeyError(venture_id)
        try:
            return upgrade(from_dict(Venture, json.loads(self._path(venture_id).read_text(encoding="utf-8"))))
        except FileNotFoundError as err:
            raise KeyError(venture_id) from err

    @_serialized
    def save(self, venture: Venture) -> None:
        if self._deleted(venture.id).exists():
            raise KeyError("This project has been deleted")
        self._path(venture.id).write_text(json.dumps(to_dict(venture), ensure_ascii=False, indent=2), encoding="utf-8")
