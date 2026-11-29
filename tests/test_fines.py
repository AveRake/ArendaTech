## @file test_fines.py
#  @brief Unit-тесты начисления штрафов
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import date

import pytest

from src.domain import (
    Category, EquipmentModel, EquipmentUnit, FineReason, Issue, Request,
    ReturnCondition, Student,
)
from src.fines import FineCalculator, FineContext


def make_context(condition, return_date=date(2026, 11, 5),
                 rate=500.0, coefficient=0.5):
    category = Category(1, "Ноутбуки", coefficient)
    model = EquipmentModel(1, "Ноутбук", category, "16/512", rate)
    unit = EquipmentUnit(1, "INV-1", model)
    student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
    request = Request(1, student, [unit],
                      date(2026, 11, 1), date(2026, 11, 5))
    issue = Issue(1, request, date(2026, 11, 1))
    return FineContext(request, issue, return_date, condition)


@pytest.fixture
def calculator():
    return FineCalculator()


class TestFines:
    def test_no_fines_for_good_on_time(self, calculator):
        fines = calculator.calculate(make_context(ReturnCondition.GOOD))
        assert fines == []
        assert calculator.total(make_context(ReturnCondition.GOOD)) == 0.0

    def test_overdue_fine(self, calculator):
        fines = calculator.calculate(make_context(
            ReturnCondition.GOOD, return_date=date(2026, 11, 7)
        ))
        assert len(fines) == 1
        assert fines[0].reason is FineReason.OVERDUE
        assert fines[0].amount == 100.0

    def test_damage_fine(self, calculator):
        fines = calculator.calculate(make_context(ReturnCondition.DAMAGED))
        assert len(fines) == 1
        assert fines[0].reason is FineReason.DAMAGE
        assert fines[0].amount == 250.0

    def test_loss_fine(self, calculator):
        fines = calculator.calculate(make_context(ReturnCondition.LOST))
        assert len(fines) == 1
        assert fines[0].reason is FineReason.LOSS
        assert fines[0].amount == 15000.0

    def test_damage_and_overdue(self, calculator):
        fines = calculator.calculate(make_context(
            ReturnCondition.DAMAGED, return_date=date(2026, 11, 7)
        ))
        reasons = {fine.reason for fine in fines}
        assert reasons == {FineReason.OVERDUE, FineReason.DAMAGE}
        assert calculator.total(make_context(
            ReturnCondition.DAMAGED, return_date=date(2026, 11, 7)
        )) == 350.0

    def test_coefficient_affects_damage(self, calculator):
        fines = calculator.calculate(make_context(
            ReturnCondition.DAMAGED, coefficient=1.0
        ))
        assert fines[0].amount == 500.0

    def test_custom_rules(self):
        calculator = FineCalculator(rules=[])
        assert calculator.calculate(make_context(ReturnCondition.LOST)) == []

    def test_fine_links_user_and_issue(self, calculator):
        context = make_context(ReturnCondition.DAMAGED)
        fine = calculator.calculate(context)[0]
        assert fine.user is context.request.user
        assert fine.issue is context.issue
