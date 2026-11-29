## @file test_pricing.py
#  @brief Unit-тесты расчёта стоимости
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import pytest

from src.domain import Category, EquipmentModel, EquipmentUnit, Student, Teacher
from src.pricing import PriceCalculator


def unit(rate=500.0, number="INV-1"):
    category = Category(1, "Ноутбуки", 0.5)
    model = EquipmentModel(1, "Ноутбук", category, "16/512", rate)
    return EquipmentUnit(1, number, model)


def student():
    return Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")


def teacher():
    return Teacher(1, "Петрова", "p@test.ru", "+7", "ИТ", "доцент")


@pytest.fixture
def calculator():
    return PriceCalculator()


class TestPriceCalculator:
    def test_student_role_discount(self, calculator):
        result = calculator.calculate([unit()], student(), 10)
        assert result.subtotal == 5000.0
        assert result.total == 4275.0
        assert result.discount_amount == 725.0

    def test_teacher_role_discount(self, calculator):
        result = calculator.calculate([unit()], teacher(), 5)
        assert result.subtotal == 2500.0
        assert result.total == 2375.0

    def test_guest_has_no_role_discount(self, calculator):
        result = calculator.calculate([unit()], None, 3)
        assert result.total == result.subtotal == 1500.0

    @pytest.mark.parametrize("days,discount", [
        (7, 0.0), (8, 0.05), (14, 0.05), (15, 0.10), (30, 0.10),
    ])
    def test_long_rental_thresholds(self, calculator, days, discount):
        result = calculator.calculate([unit()], None, days)
        expected = round(500.0 * days * (1 - discount), 2)
        assert result.total == expected

    def test_volume_discount(self, calculator):
        units = [unit(number=f"INV-{i}") for i in range(1, 4)]
        result = calculator.calculate(units, None, 3)
        assert result.subtotal == 4500.0
        assert result.total == 4365.0

    def test_two_units_no_volume_discount(self, calculator):
        units = [unit(number="INV-1"), unit(number="INV-2")]
        result = calculator.calculate(units, None, 1)
        assert result.total == 1000.0

    def test_combined_discounts(self, calculator):
        units = [unit(number=f"INV-{i}") for i in range(1, 4)]
        result = calculator.calculate(units, student(), 15)
        expected = round(500.0 * 15 * 3 * 0.9 * 0.90 * 0.97, 2)
        assert result.total == expected
        assert len(result.lines) == 3

    def test_empty_units_rejected(self, calculator):
        with pytest.raises(Exception):
            calculator.calculate([], student(), 3)

    def test_zero_days_rejected(self, calculator):
        with pytest.raises(Exception):
            calculator.calculate([unit()], student(), 0)

    def test_describe(self, calculator):
        result = calculator.calculate([unit()], student(), 10)
        text = PriceCalculator.describe(result)
        assert "10%" in text and "5%" in text

    def test_describe_without_discounts(self, calculator):
        result = calculator.calculate([unit()], None, 1)
        assert PriceCalculator.describe(result) == "Без скидок"

    def test_custom_rules(self):
        calculator = PriceCalculator(rules=[])
        result = calculator.calculate([unit()], student(), 10)
        assert result.total == result.subtotal == 5000.0
