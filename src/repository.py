## @file repository.py
#  @brief Хранилище состояния проекта
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Protocol, Tuple

from .domain import NotificationJournal
from .registry import RentalRegistry
from .serialization import dump_state, load_state


## @brief Интерфейс хранилища
class RentalRepository(Protocol):
    def save(self, registry: RentalRegistry, journal: NotificationJournal) -> None: ...
    def load(self) -> Tuple[RentalRegistry, NotificationJournal]: ...


## @brief JSON-хранилище с атомарной записью
class JsonRentalRepository:
    def __init__(self, path):
        self._path = Path(path)

    @property
    def path(self) -> Path:
        return self._path

    def save(self, registry: RentalRegistry,
             journal: NotificationJournal) -> None:
        payload = dump_state(registry, journal)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            dir=str(self._path.parent), prefix=".rental-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2)
            os.replace(temp_name, self._path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def load(self) -> Tuple[RentalRegistry, NotificationJournal]:
        with open(self._path, encoding="utf-8") as stream:
            payload = json.load(stream)
        return load_state(payload)
