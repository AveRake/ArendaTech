## @file test_reports.py
#  @brief Unit-тесты построения отчёта
#  @author Колганов Иван
#  @date 2026-02-10
#  @version 2.0

from datetime import date, timedelta

from src.domain import Employee, Student, UserRole
from src.service import RentalService


def build_filled_service():
    service = RentalService()
    laptops = service.add_category("Ноутбуки", damage_coefficient=0.10)
    projectors = service.add_category("Проекторы", damage_coefficient=0.20)
    laptop = service.add_model("Ноутбук", laptops, "16GB", 500.0)
    projector = service.add_model("Проектор", projectors, "4200 лм", 700.0)
    service.add_unit(laptop, "INV-001")
    service.add_unit(laptop, "INV-002")
    service.add_unit(projector, "INV-003")
    return service, laptop


## @brief Тест статистики по единицам техники
def test_statistics_units_and_categories():
    service, _ = build_filled_service()
    stats = service.report().statistics()
    assert stats["units_total"] == 3
    assert stats["units_available"] == 3
    assert stats["by_category"] == {"Ноутбуки": 2, "Проекторы": 1}


## @brief Тест статистики по деньгам и активным выдачам
def test_statistics_money_and_active():
    service, laptop = build_filled_service()
    student = Student(1, "Иванов И.И.", "i@test.ru", "+79990000000",
                      "123", "ИТ-01", "ФИТ")
    admin = Employee(2, "Сидорова А.А.", "a@test.ru", "+79992222222",
                     "EMP-1", UserRole.ADMINISTRATOR)
    service.registry.add_person(student)
    service.registry.add_person(admin)
    unit = service.registry.units_of_model(laptop.id)[0]
    start = date(2026, 2, 10)
    end = start + timedelta(days=10)
    request = service.create_request(student, [unit], start, end)
    service.approve_request(request, admin)
    service.issue_equipment(request, admin, start)

    report = service.report()
    stats = report.statistics()
    assert stats["issues_total"] == 1
    assert stats["issues_open"] == 1
    assert stats["revenue"] == request.price.total
    assert stats["units_available"] == 2
    assert len(report.active_issues()) == 1


## @brief Тест текста отчёта
def test_report_text():
    service, _ = build_filled_service()
    text = service.report().to_text()
    assert "ОТЧЁТ «АРЕНДАТЕХ»" in text
    assert "Единиц техники: 3" in text
    assert "Ноутбуки — 2 ед." in text
