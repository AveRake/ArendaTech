## @file test_service.py
#  @brief Интеграционные тесты сервиса
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import timedelta

import pytest

from src.domain import (
    AccessDeniedError, FineReason, InvalidTransition, RequestStatus,
    ReturnCondition, UnitStatus, ValidationError,
)


def approved_request(demo):
    request = demo.service.create_request(
        demo.student, [demo.unit], demo.start, demo.end
    )
    demo.service.approve_request(request, demo.admin)
    return request


class TestIssue:
    def test_issue_approved_request(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        assert issue.is_open
        assert request.status is RequestStatus.ISSUED
        assert demo.unit.status is UnitStatus.ISSUED

    def test_cannot_issue_pending(self, demo):
        request = demo.service.create_request(
            demo.student, [demo.unit], demo.start, demo.end
        )
        with pytest.raises(InvalidTransition):
            demo.service.issue_equipment(request, demo.technician, demo.start)

    def test_cannot_issue_before_start(self, demo):
        request = approved_request(demo)
        with pytest.raises(ValidationError):
            demo.service.issue_equipment(
                request, demo.technician, demo.start - timedelta(days=1)
            )

    def test_student_cannot_issue(self, demo):
        request = approved_request(demo)
        with pytest.raises(AccessDeniedError):
            demo.service.issue_equipment(request, demo.student, demo.start)


class TestReturn:
    def test_return_good(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        fines = demo.service.return_equipment(
            issue, demo.technician, demo.end, ReturnCondition.GOOD
        )
        assert fines == []
        assert request.status is RequestStatus.CLOSED
        assert demo.unit.status is UnitStatus.AVAILABLE
        assert not issue.is_open

    def test_return_damaged(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        fines = demo.service.return_equipment(
            issue, demo.technician, demo.end, ReturnCondition.DAMAGED
        )
        assert len(fines) == 1
        assert fines[0].reason is FineReason.DAMAGE
        assert fines[0].amount == 250.0
        assert demo.unit.status is UnitStatus.IN_REPAIR
        assert demo.service.registry.fines()[0] is fines[0]

    def test_return_lost(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        fines = demo.service.return_equipment(
            issue, demo.technician, demo.end, ReturnCondition.LOST
        )
        assert fines[0].reason is FineReason.LOSS
        assert demo.unit.status is UnitStatus.WRITTEN_OFF

    def test_return_overdue(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        fines = demo.service.return_equipment(
            issue, demo.technician, demo.end + timedelta(days=3),
            ReturnCondition.GOOD,
        )
        assert len(fines) == 1
        assert fines[0].reason is FineReason.OVERDUE
        assert fines[0].amount == 150.0

    def test_double_return(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        demo.service.return_equipment(
            issue, demo.technician, demo.end, ReturnCondition.GOOD
        )
        with pytest.raises(ValidationError):
            demo.service.return_equipment(
                issue, demo.technician, demo.end, ReturnCondition.GOOD
            )

    def test_student_cannot_return(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        with pytest.raises(AccessDeniedError):
            demo.service.return_equipment(
                issue, demo.student, demo.end, ReturnCondition.GOOD
            )


class TestReportAndJournal:
    def test_report_after_lifecycle(self, demo):
        request = approved_request(demo)
        issue = demo.service.issue_equipment(
            request, demo.technician, demo.start
        )
        demo.service.return_equipment(
            issue, demo.technician, demo.end + timedelta(days=2),
            ReturnCondition.DAMAGED,
        )
        stats = demo.service.report().statistics()
        assert stats["requests_total"] == 1
        assert stats["requests_by_status"] == {"Закрыта": 1}
        assert stats["issues_total"] == 1
        assert stats["issues_open"] == 0
        assert stats["fines_total"] == 350.0
        assert stats["fines_unpaid"] == 350.0
        assert stats["revenue"] == request.price.total
        assert stats["units_available"] == 1

    def test_report_text(self, demo):
        approved_request(demo)
        text = demo.service.report().to_text()
        assert "ОТЧЁТ" in text and "Заявок: 1" in text

    def test_journal_messages(self, demo):
        request = approved_request(demo)
        demo.service.issue_equipment(request, demo.technician, demo.start)
        messages = [item.message for item in demo.service.journal.all()]
        assert any("создана" in message for message in messages)
        assert any("одобрена" in message for message in messages)
        assert any("выдана" in message for message in messages)
        assert len(demo.service.journal.for_user(demo.student)) == 3
