## @file conftest.py
#  @brief Общие фикстуры тестов «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from src.domain import UserRole
from src.service import RentalService


@pytest.fixture
def today():
    return date(2026, 11, 1)


@pytest.fixture
def demo(today):
    service = RentalService()
    student = service.add_student(
        "Иванов Иван", "ivanov@test.ru", "+70000000001",
        "S-1", "ИТ-01", "ФИТ",
    )
    teacher = service.add_teacher(
        "Петрова Анна", "petrova@test.ru", "+70000000002",
        "Кафедра ИТ", "доцент",
    )
    admin = service.add_employee(
        "Админ Админов", "admin@test.ru", "+70000000003", "T-1",
        UserRole.ADMINISTRATOR,
    )
    technician = service.add_employee(
        "Техник Техников", "tech@test.ru", "+70000000004", "T-2",
        UserRole.TECHNICIAN,
    )
    category = service.add_category("Ноутбуки", 0.5)
    model = service.add_model("Ноутбук", category, "16/512", 500.0)
    unit = service.add_unit(model, "INV-001")
    second_unit = service.add_unit(model, "INV-002")
    start = today + timedelta(days=1)
    end = start + timedelta(days=5)
    return SimpleNamespace(
        service=service,
        student=student,
        teacher=teacher,
        admin=admin,
        technician=technician,
        category=category,
        model=model,
        unit=unit,
        second_unit=second_unit,
        start=start,
        end=end,
        today=today,
    )
