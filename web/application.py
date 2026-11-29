## @file application.py
#  @brief Прикладной слой веб-адаптера «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Адаптер публикует существующий сервис RentalService по HTTP.
#  Бизнес-логика не дублируется: заявка создаётся через RequestDesk,
#  стоимость считает PriceCalculator, доступность — домен.

import threading
from datetime import date, timedelta

from src.domain import (
    Guest, NotAvailableError, Student, Teacher, ValidationError,
    reserving_requests,
)
from src.service import RentalService


## @brief Прикладной слой веб-адаптера
class RentalWebApp:
    def __init__(self, units_per_model: int = 40):
        self._lock = threading.Lock()
        self._service = RentalService()
        self._seed(units_per_model)

    @property
    def service(self) -> RentalService:
        return self._service

    def _seed(self, units_per_model: int) -> None:
        service = self._service
        self.admin = service.add_employee(
            "Администратор пункта выдачи", "admin@example.com",
            "+7 999 000-00-00", "T-100",
        )
        laptops = service.add_category("Ноутбуки", 0.5)
        projectors = service.add_category("Проекторы", 1.0)
        cameras = service.add_category("Фототехника", 1.5)
        self.models = [
            service.add_model("Ноутбук Lenovo ThinkPad E14", laptops,
                              "16 ГБ / 512 ГБ SSD", 500.0),
            service.add_model("Проектор Epson EB-X51", projectors,
                              "XGA, 3800 лм", 700.0),
            service.add_model("Фотоаппарат Canon EOS 250D", cameras,
                              "24 Мп, kit 18-55", 900.0),
        ]
        for model in self.models:
            for index in range(1, units_per_model + 1):
                service.add_unit(model, f"INV-{model.id:02d}-{index:03d}")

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
                "units_available": sum(1 for unit in units if unit.is_available()),
            })
        return result

    ## @brief Создать заявку из данных формы
    #  @return (HTTP-код, словарь ответа)
    def create_request(self, payload: dict):
        with self._lock:
            data = self._validate(payload)
            unit = self._find_free_unit(
                data["model_id"], data["start"], data["end"]
            )
            user = self._make_user(data)
            request = self._service.create_request(
                user, [unit], data["start"], data["end"]
            )
            return 201, {
                "id": request.id,
                "status": request.status.value,
                "model": unit.model.name,
                "inventory_number": unit.inventory_number,
                "start_date": request.start_date.isoformat(),
                "end_date": request.end_date.isoformat(),
                "days": request.days,
                "subtotal": request.price.subtotal,
                "discount_amount": request.price.discount_amount,
                "discounts": list(request.price.lines),
                "total": request.price.total,
            }

    def _validate(self, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise ValidationError("Ожидается JSON-объект")
        full_name = str(payload.get("full_name", "")).strip()
        if not full_name:
            raise ValidationError("Укажите ФИО")
        role = str(payload.get("role", "student")).strip()
        if role not in ("student", "teacher", "guest"):
            raise ValidationError("Роль должна быть student, teacher или guest")
        model_id, days = self._parse_numbers(payload)
        start = payload.get("start_date") or date.today() + timedelta(days=1)
        start = date.fromisoformat(start) if isinstance(start, str) else start
        return {
            "full_name": full_name, "role": role, "model_id": model_id,
            "days": days, "start": start, "end": start + timedelta(days=days),
        }

    @staticmethod
    def _parse_numbers(payload: dict):
        try:
            model_id = int(payload.get("model_id"))
        except (TypeError, ValueError) as exc:
            raise ValidationError("Выберите модель техники") from exc
        try:
            days = int(payload.get("days", 0))
        except (TypeError, ValueError) as exc:
            raise ValidationError("Срок аренды должен быть числом") from exc
        if not 1 <= days <= 30:
            raise ValidationError("Срок аренды должен быть от 1 до 30 суток")
        return model_id, days

    def _find_free_unit(self, model_id: int, start, end):
        model = self._service.registry.get_model(model_id)
        for unit in self._service.registry.available_units(model.id):
            if not self._is_busy(unit, start, end):
                return unit
        raise NotAvailableError(
            f"На выбранные даты нет свободных единиц модели «{model.name}»"
        )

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
