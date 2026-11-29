## @file test_requests.py
#  @brief Тесты сценариев оформления и обработки заявок
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import timedelta

import pytest

from src.domain import (
    AccessDeniedError, InvalidTransition, NotAvailableError, RequestStatus,
    ValidationError,
)


class TestCreateRequest:
    def test_create_pending_with_price(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        assert request.status is RequestStatus.PENDING
        assert request.id == 1
        assert request.days == 5
        assert request.price.total == 2250.0  # 500*15? -> 5 days, 10% role
        assert len(demo.service.journal.all()) == 1

    def test_price_student_five_days(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        assert request.price.subtotal == 2500.0
        assert request.price.total == 2250.0

    def test_empty_units(self, demo):
        with pytest.raises(ValidationError):
            demo.service.create_request(demo.student, [], demo.start, demo.end)

    def test_no_user(self, demo):
        with pytest.raises(ValidationError):
            demo.service.create_request(None, [demo.unit], demo.start, demo.end)

    def test_unavailable_unit(self, demo):
        demo.unit.mark_issued()
        with pytest.raises(NotAvailableError):
            demo.service.create_request(
                demo.student, [demo.unit], demo.start, demo.end
            )

    def test_conflict_with_pending_request(self, demo):
        demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        with pytest.raises(NotAvailableError):
            demo.service.create_request(
                demo.teacher, [demo.unit], demo.start, demo.end
            )

    def test_back_to_back_periods_allowed(self, demo):
        demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        adjacent = demo.service.create_request(
            demo.teacher, [demo.unit], demo.end, demo.end + timedelta(days=3)
        )
        assert adjacent.id == 2

    def test_different_units_same_period(self, demo):
        first = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        second = demo.service.create_request(
            demo.student, [demo.second_unit], demo.start, demo.end
        )
        assert first.id != second.id

    def test_invalid_period(self, demo):
        with pytest.raises(ValidationError):
            demo.service.create_request(
                demo.student, [demo.unit], demo.end, demo.start
            )


class TestApproveReject:
    def test_admin_approves(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        demo.service.approve_request(request, demo.admin)
        assert request.status is RequestStatus.APPROVED

    def test_technician_approves(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        demo.service.approve_request(request, demo.technician)
        assert request.status is RequestStatus.APPROVED

    def test_student_cannot_approve(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        with pytest.raises(AccessDeniedError):
            demo.service.approve_request(request, demo.student)

    def test_cannot_approve_twice(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        demo.service.approve_request(request, demo.admin)
        with pytest.raises(InvalidTransition):
            demo.service.approve_request(request, demo.admin)

    def test_reject_with_reason(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        demo.service.reject_request(request, demo.admin, "нет техники")
        assert request.status is RequestStatus.REJECTED
        assert request.reject_reason == "нет техники"
        assert "нет техники" in demo.service.journal.all()[-1].message

    def test_reject_frees_period(self, demo):
        first = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        demo.service.reject_request(first, demo.admin)
        second = demo.service.create_request(
            demo.teacher, [demo.unit], demo.start, demo.end
        )
        assert second.status is RequestStatus.PENDING
