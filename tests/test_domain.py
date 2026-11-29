## @file test_domain.py
#  @brief Unit-тесты предметной области
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import date, timedelta

import pytest

from src.domain import (
    Category, Employee, EquipmentModel, EquipmentUnit, Fine, FineReason,
    InvalidTransition, Issue, Person, Request, RequestStatus,
    ReturnCondition, Student, Teacher, UnitStatus, UserRole, ValidationError,
)


def make_unit(number="INV-1", status=UnitStatus.AVAILABLE):
    category = Category(1, "Ноутбуки", 0.5)
    model = EquipmentModel(1, "Ноутбук", category, "16/512", 500.0)
    return EquipmentUnit(1, number, model, status)


class TestPeople:
    def test_person_fields(self):
        person = Person(1, "Иванов И.И.", "i@test.ru", "+7")
        assert person.get_fio() == "Иванов И.И."
        assert person.get_email() == "i@test.ru"

    def test_person_empty_fio(self):
        with pytest.raises(ValidationError):
            Person(1, "  ", "i@test.ru", "+7")

    def test_person_bad_email(self):
        with pytest.raises(ValidationError):
            Person(1, "Иванов", "bad-email", "+7")

    def test_set_email_valid(self):
        person = Person(1, "Иванов", "old@test.ru", "+7")
        assert person.set_email("new@test.ru") is True
        assert person.get_email() == "new@test.ru"

    def test_set_email_invalid(self):
        person = Person(1, "Иванов", "old@test.ru", "+7")
        assert person.set_email("") is False
        assert person.set_email("no-at") is False
        assert person.get_email() == "old@test.ru"

    def test_student_role(self):
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        assert student.role is UserRole.STUDENT
        assert student.get_group() == "ИТ-01"

    def test_teacher_role(self):
        teacher = Teacher(1, "Петрова", "p@test.ru", "+7", "ИТ", "доцент")
        assert teacher.role is UserRole.TEACHER
        assert teacher.get_department() == "ИТ"

    def test_employee_roles(self):
        admin = Employee(1, "Админ", "a@test.ru", "+7", "T-1")
        tech = Employee(2, "Техник", "t@test.ru", "+7", "T-2",
                        UserRole.TECHNICIAN)
        assert admin.role is UserRole.ADMINISTRATOR
        assert tech.role is UserRole.TECHNICIAN

    def test_employee_rejects_student_role(self):
        with pytest.raises(ValidationError):
            Employee(1, "Админ", "a@test.ru", "+7", "T-1", UserRole.STUDENT)


class TestEquipment:
    def test_category_validation(self):
        with pytest.raises(ValidationError):
            Category(1, "")
        with pytest.raises(ValidationError):
            Category(1, "Ноутбуки", -1)

    def test_model_validation(self):
        category = Category(1, "Ноутбуки")
        with pytest.raises(ValidationError):
            EquipmentModel(1, "", category, "x", 100)
        with pytest.raises(ValidationError):
            EquipmentModel(1, "Ноутбук", category, "x", 0)

    def test_unit_available_by_default(self):
        unit = make_unit()
        assert unit.is_available()
        assert unit.status is UnitStatus.AVAILABLE

    def test_unit_mark_issued(self):
        unit = make_unit()
        unit.mark_issued()
        assert unit.status is UnitStatus.ISSUED
        assert not unit.is_available()
        with pytest.raises(ValidationError):
            unit.mark_issued()

    @pytest.mark.parametrize("condition,expected", [
        (ReturnCondition.GOOD, UnitStatus.AVAILABLE),
        (ReturnCondition.DAMAGED, UnitStatus.IN_REPAIR),
        (ReturnCondition.LOST, UnitStatus.WRITTEN_OFF),
    ])
    def test_apply_return(self, condition, expected):
        unit = make_unit()
        unit.mark_issued()
        unit.apply_return(condition)
        assert unit.status is expected


class TestRequest:
    def make_request(self, start=date(2026, 11, 1), end=date(2026, 11, 5),
                     status=RequestStatus.PENDING):
        unit = make_unit()
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        return Request(1, student, [unit], start, end, status)

    def test_days(self):
        assert self.make_request().days == 4

    def test_empty_units(self):
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        with pytest.raises(ValidationError):
            Request(1, student, [], date(2026, 11, 1), date(2026, 11, 2))

    def test_duplicate_units(self):
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        unit = make_unit()
        with pytest.raises(ValidationError):
            Request(1, student, [unit, unit],
                    date(2026, 11, 1), date(2026, 11, 2))

    def test_end_before_start(self):
        with pytest.raises(ValidationError):
            self.make_request(date(2026, 11, 5), date(2026, 11, 1))

    def test_equal_dates(self):
        with pytest.raises(ValidationError):
            self.make_request(date(2026, 11, 1), date(2026, 11, 1))

    def test_too_long(self):
        with pytest.raises(ValidationError):
            self.make_request(date(2026, 11, 1), date(2026, 12, 5))

    def test_allowed_transitions(self):
        request = self.make_request()
        request.approve()
        assert request.status is RequestStatus.APPROVED
        request.transition(RequestStatus.ISSUED)
        assert request.status is RequestStatus.ISSUED
        request.transition(RequestStatus.CLOSED)
        assert request.status is RequestStatus.CLOSED

    def test_invalid_transition(self):
        request = self.make_request()
        with pytest.raises(InvalidTransition):
            request.transition(RequestStatus.ISSUED)
        assert request.status is RequestStatus.PENDING

    def test_reject_sets_reason(self):
        request = self.make_request()
        request.reject("нет в наличии")
        assert request.status is RequestStatus.REJECTED
        assert request.reject_reason == "нет в наличии"

    def test_terminal_statuses(self):
        request = self.make_request()
        request.reject()
        with pytest.raises(InvalidTransition):
            request.approve()

    def test_overlaps(self):
        request = self.make_request(date(2026, 11, 1), date(2026, 11, 5))
        assert request.overlaps(date(2026, 11, 2), date(2026, 11, 4))
        assert request.overlaps(date(2026, 10, 30), date(2026, 11, 2))
        assert not request.overlaps(date(2026, 11, 5), date(2026, 11, 7))
        assert not request.overlaps(date(2026, 10, 30), date(2026, 11, 1))

    def test_back_to_back_allowed(self):
        request = self.make_request(date(2026, 11, 1), date(2026, 11, 5))
        assert not request.overlaps(date(2026, 11, 5), date(2026, 11, 8))


class TestIssueAndFine:
    def test_issue_close_and_overdue(self):
        unit = make_unit()
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        request = Request(1, student, [unit], date(2026, 11, 1),
                          date(2026, 11, 5))
        issue = Issue(1, request, date(2026, 11, 1))
        assert issue.is_open
        assert issue.overdue_days(date(2026, 11, 5)) == 0
        assert issue.overdue_days(date(2026, 11, 7)) == 2
        issue.close(date(2026, 11, 7), ReturnCondition.GOOD)
        assert not issue.is_open
        assert issue.condition is ReturnCondition.GOOD

    def test_issue_double_close(self):
        unit = make_unit()
        student = Student(1, "Иванов", "i@test.ru", "+7", "S-1", "ИТ-01", "ФИТ")
        request = Request(1, student, [unit], date(2026, 11, 1),
                          date(2026, 11, 5))
        issue = Issue(1, request, date(2026, 11, 1))
        issue.close(date(2026, 11, 5), ReturnCondition.GOOD)
        with pytest.raises(ValidationError):
            issue.close(date(2026, 11, 6), ReturnCondition.GOOD)

    def test_fine_payment(self):
        fine = Fine(1, FineReason.DAMAGE, 250.0)
        assert fine.get_amount() == 250.0
        assert not fine.paid
        fine.pay()
        assert fine.paid

    def test_negative_fine(self):
        with pytest.raises(ValidationError):
            Fine(1, FineReason.DAMAGE, -1)
