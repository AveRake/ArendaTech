## @file application.py
#  @brief Прикладной слой веб-адаптера «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.1
#
#  @details Адаптер публикует существующий сервис RentalService по HTTP.
#  Бизнес-логика не дублируется: заявка создаётся через RequestDesk,
#  стоимость считает PriceCalculator, доступность — домен.
#  Валидация вынесена в validation.py, представление — в views.py,
#  каталог — в seed.py.

import threading
from datetime import date
from types import SimpleNamespace

from src.domain import (
    Guest, NotAvailableError, ReturnCondition, Student, Teacher,
    ValidationError, EquipmentUnit, reserving_requests,
)
from src.service import RentalService

from .seed import seed_catalog
from .validation import ROLE_MAP, validate_quote, validate_request
from .views import find_issue, request_view

RETURN_MAP = {
    "good": ReturnCondition.GOOD,
    "damaged": ReturnCondition.DAMAGED,
    "lost": ReturnCondition.LOST,
}


## @brief Прикладной слой веб-адаптера
class RentalWebApp:
    def __init__(self, units_per_model: int = 40):
        self._lock = threading.Lock()
        self._service = RentalService()
        (self.admin, self.technician,
         self.models) = seed_catalog(self._service, units_per_model)

    @property
    def service(self) -> RentalService:
        return self._service

    ## @brief Каталог моделей с числом единиц
    def catalog(self) -> list:
        result = []
        for model in self.models:
            units = self._service.registry.units_of_model(model.id)
            result.append({
                "id": model.id,
                "name": model.name,
                "category": model.category.name,
                "characteristics": model._characteristics,
                "daily_rate": model.daily_rate,
                "units_total": len(units),
                "units_available": sum(
                    1 for unit in units if unit.is_available()
                ),
            })
        return result

    ## @brief Список всех заявок, новые сверху
    def list_requests(self) -> dict:
        with self._lock:
            requests = sorted(self._service.registry.requests(),
                              key=lambda item: item.id, reverse=True)
            return {
                "requests": [
                    self._request_view(item) for item in requests
                ]
            }

    ## @brief Предварительный расчёт стоимости
    def quote(self, payload: dict) -> dict:
        data = validate_quote(payload)
        model = self._service.registry.get_model(data["model_id"])
        units = [
            EquipmentUnit(-index, f"QUOTE-{index}", model)
            for index in range(1, data["quantity"] + 1)
        ]
        user = SimpleNamespace(role=ROLE_MAP[data["role"]])
        price = self._service.pricing.calculate(units, user, data["days"])
        return {
            "model": model.name,
            "daily_rate": model.daily_rate,
            "days": data["days"],
            "quantity": data["quantity"],
            "subtotal": price.subtotal,
            "discount_amount": price.discount_amount,
            "discounts": list(price.lines),
            "total": price.total,
        }

    ## @brief Создать заявку из данных формы
    #  @return (HTTP-код, словарь ответа)
    def create_request(self, payload: dict):
        with self._lock:
            data = validate_request(payload)
            units = self._find_free_units(
                data["model_id"], data["start"], data["end"],
                data["quantity"],
            )
            user = self._make_user(data)
            request = self._service.create_request(
                user, units, data["start"], data["end"]
            )
            return 201, self._request_view(request)

    ## @brief Действие администратора или техника над заявкой
    #  @return (HTTP-код, словарь ответа)
    def request_action(self, request_id: int, action: str,
                       payload: dict | None = None):
        payload = payload or {}
        with self._lock:
            request = self._service.registry.get_request(request_id)
            if action == "approve":
                self._service.approve_request(request, self.admin)
            elif action == "reject":
                reason = str(payload.get("reason", "")).strip()
                self._service.reject_request(request, self.admin, reason)
            elif action == "issue":
                issue_date = max(date.today(), request.start_date)
                self._service.issue_equipment(
                    request, self.technician, issue_date
                )
            elif action == "return":
                self._return_request(request, payload)
            else:
                raise ValidationError("Неизвестное действие")
            return 200, self._request_view(request)

    def _return_request(self, request, payload: dict) -> None:
        issue = find_issue(self._service.registry, request.id)
        if issue is None or not issue.is_open:
            raise ValidationError("По заявке нет открытой выдачи")
        condition = RETURN_MAP.get(
            str(payload.get("condition", "good")).lower(),
            ReturnCondition.GOOD,
        )
        return_date = max(date.today(), issue.issue_date)
        self._service.return_equipment(
            issue, self.technician, return_date, condition
        )

    def _request_view(self, request) -> dict:
        return request_view(request, self._service.registry)

    def _find_free_units(self, model_id: int, start, end, quantity: int):
        model = self._service.registry.get_model(model_id)
        candidates = [
            unit for unit in self._service.registry.available_units(model.id)
            if not self._is_busy(unit, start, end)
        ]
        if len(candidates) < quantity:
            total = len(self._service.registry.units_of_model(model.id))
            raise NotAvailableError(
                f"На выбранные даты свободно {len(candidates)} из {total} "
                f"единиц модели «{model.name}», нужно {quantity}"
            )
        return candidates[:quantity]

    def _is_busy(self, unit, start, end) -> bool:
        return any(
            unit in request.units and request.overlaps(start, end)
            for request in reserving_requests(self._service.registry.requests())
        )

    def _make_user(self, data: dict):
        registry = self._service.registry
        person_id = registry.next_id("person")
        email = f"user{person_id}@example.com"
        if data["role"] == "student":
            person = Student(person_id, data["full_name"], email, "",
                             f"S-{person_id}", "ИТ-01", "ФИТ")
        elif data["role"] == "teacher":
            person = Teacher(person_id, data["full_name"], email, "",
                             "Кафедра информатики", "преподаватель")
        else:
            person = Guest(person_id, data["full_name"])
        return registry.add_person(person)
