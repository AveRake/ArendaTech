## @file registry.py
#  @brief Реестр объектов «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Реестр хранит все объекты предметной области и выдаёт
#  уникальные идентификаторы под блокировкой (замечание D-02 из ЛР4).

from threading import RLock
from typing import Dict, List, Optional

from .domain import (
    Category, EquipmentModel, EquipmentUnit, Fine, Issue, Person,
    Request, RequestStatus, UnitStatus,
)
from .domain.errors import NotFoundError


## @brief Хранилище объектов проекта
class RentalRegistry:
    def __init__(self):
        self._lock = RLock()
        self._people: Dict[int, Person] = {}
        self._models: Dict[int, EquipmentModel] = {}
        self._units: Dict[int, EquipmentUnit] = {}
        self._requests: Dict[int, Request] = {}
        self._issues: Dict[int, Issue] = {}
        self._fines: Dict[int, Fine] = {}
        self._counters = {
            "person": 0, "model": 0, "unit": 0,
            "request": 0, "issue": 0, "fine": 0,
        }

    # --- счётчики -----------------------------------------------------
    ## @brief Выдать следующий идентификатор указанного вида
    def next_id(self, kind: str) -> int:
        if kind not in self._counters:
            raise KeyError(f"Неизвестный вид объекта: {kind}")
        with self._lock:
            self._counters[kind] += 1
            return self._counters[kind]

    @property
    def counters(self) -> dict:
        with self._lock:
            return dict(self._counters)

    def restore_counters(self, counters: dict) -> None:
        with self._lock:
            for kind, value in counters.items():
                if kind in self._counters:
                    self._counters[kind] = int(value)

    # --- добавление ---------------------------------------------------
    def add_person(self, person: Person) -> Person:
        with self._lock:
            self._people[person.id] = person
        return person

    def add_model(self, model: EquipmentModel) -> EquipmentModel:
        with self._lock:
            self._models[model.id] = model
        return model

    def add_unit(self, unit: EquipmentUnit) -> EquipmentUnit:
        with self._lock:
            self._units[unit.id] = unit
        return unit

    def add_request(self, request: Request) -> Request:
        with self._lock:
            self._requests[request.id] = request
        return request

    def add_issue(self, issue: Issue) -> Issue:
        with self._lock:
            self._issues[issue.id] = issue
        return issue

    def add_fine(self, fine: Fine) -> Fine:
        with self._lock:
            self._fines[fine.id] = fine
        return fine

    # --- выборки ------------------------------------------------------
    def people(self) -> List[Person]:
        return list(self._people.values())

    def models(self) -> List[EquipmentModel]:
        return list(self._models.values())

    def units(self) -> List[EquipmentUnit]:
        return list(self._units.values())

    def requests(self) -> List[Request]:
        return list(self._requests.values())

    def issues(self) -> List[Issue]:
        return list(self._issues.values())

    def fines(self) -> List[Fine]:
        return list(self._fines.values())

    def get_person(self, person_id: int) -> Person:
        return self._get(self._people, person_id, "Пользователь")

    def get_model(self, model_id: int) -> EquipmentModel:
        return self._get(self._models, model_id, "Модель")

    def get_unit(self, unit_id: int) -> EquipmentUnit:
        return self._get(self._units, unit_id, "Единица техники")

    def get_request(self, request_id: int) -> Request:
        return self._get(self._requests, request_id, "Заявка")

    def get_issue(self, issue_id: int) -> Issue:
        return self._get(self._issues, issue_id, "Выдача")

    def find_unit_by_inventory(self, inventory_number: str) -> EquipmentUnit:
        for unit in self._units.values():
            if unit.inventory_number == inventory_number:
                return unit
        raise NotFoundError(f"Инвентарный номер {inventory_number} не найден")

    def units_of_model(self, model_id: int) -> List[EquipmentUnit]:
        return [unit for unit in self._units.values()
                if unit.model.id == model_id]

    def available_units(self, model_id: int) -> List[EquipmentUnit]:
        return [unit for unit in self.units_of_model(model_id)
                if unit.is_available()]

    def categories(self) -> List[Category]:
        seen = {}
        for model in self._models.values():
            seen[model.category.id] = model.category
        return list(seen.values())

    def active_issues(self) -> List[Issue]:
        return [issue for issue in self._issues.values() if issue.is_open]

    def overdue_issues(self, today=None) -> List[Issue]:
        from .domain.request import parse_date
        check = parse_date(today) if today else None
        from datetime import date as date_cls
        check = check or date_cls.today()
        return [issue for issue in self.active_issues()
                if check > issue.request.end_date]

    def clear(self) -> None:
        with self._lock:
            self._people.clear()
            self._models.clear()
            self._units.clear()
            self._requests.clear()
            self._issues.clear()
            self._fines.clear()
            for kind in self._counters:
                self._counters[kind] = 0

    @staticmethod
    def _get(storage, object_id, title):
        try:
            return storage[object_id]
        except KeyError as exc:
            raise NotFoundError(f"{title} №{object_id} не найден") from exc
