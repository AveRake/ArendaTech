## @file test_repository.py
#  @brief Тесты JSON-хранилища и целостности ссылок
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

from datetime import timedelta

from src.domain import RequestStatus, ReturnCondition
from src.repository import JsonRentalRepository
from src.service import RentalService


def lifecycle_with_two_requests(demo):
    first = demo.service.create_request(
        demo.student, [demo.unit], demo.start, demo.end
    )
    demo.service.approve_request(first, demo.admin)
    issue = demo.service.issue_equipment(first, demo.technician, demo.start)
    demo.service.return_equipment(
        issue, demo.technician, demo.end + timedelta(days=2),
        ReturnCondition.DAMAGED,
    )
    second = demo.service.create_request(
        demo.teacher, [demo.second_unit],
        demo.start + timedelta(days=10), demo.end + timedelta(days=10),
    )
    return first, issue, second


class TestJsonRepository:
    def test_round_trip(self, demo, tmp_path):
        first, issue, second = lifecycle_with_two_requests(demo)
        path = tmp_path / "state.json"
        demo.service.save(path)

        loaded = RentalService().load(path)
        assert len(loaded.registry.requests()) == 2
        assert len(loaded.registry.issues()) == 1
        assert len(loaded.registry.fines()) == 2
        assert len(loaded.journal.all()) > 0
        assert loaded.registry.get_request(first.id).status is RequestStatus.CLOSED
        assert loaded.registry.get_request(second.id).status is RequestStatus.PENDING

    def test_issue_references_correct_request(self, demo, tmp_path):
        first, issue, second = lifecycle_with_two_requests(demo)
        path = tmp_path / "state.json"
        demo.service.save(path)
        loaded = RentalService().load(path)
        restored = loaded.registry.get_issue(issue.id)
        assert restored.request.id == first.id
        assert restored.request.id != second.id
        assert restored.condition is ReturnCondition.DAMAGED
        assert restored.return_date == issue.return_date

    def test_counters_continue_after_load(self, demo, tmp_path):
        first, issue, second = lifecycle_with_two_requests(demo)
        path = tmp_path / "state.json"
        demo.service.save(path)
        loaded = RentalService().load(path)
        third = loaded.create_request(
            loaded.registry.get_person(demo.student.id),
            [loaded.registry.get_unit(demo.second_unit.id)],
            demo.start + timedelta(days=20),
            demo.end + timedelta(days=20),
        )
        assert third.id == 3
        assert loaded.registry.next_id("issue") == 2

    def test_fine_payment_preserved(self, demo, tmp_path):
        first, issue, second = lifecycle_with_two_requests(demo)
        demo.service.registry.fines()[0].pay()
        path = tmp_path / "state.json"
        demo.service.save(path)
        loaded = RentalService().load(path)
        assert loaded.registry.fines()[0].paid is True

    def test_overwrite(self, demo, tmp_path):
        path = tmp_path / "state.json"
        repo = JsonRentalRepository(path)
        demo.service.repository = repo
        demo.service.save()
        first_size = path.stat().st_size
        assert first_size > 0
        demo.service.save()
        assert path.stat().st_size >= first_size
        loaded = RentalService().load(path)
        assert loaded.registry.requests() == []

    def test_parent_directories_created(self, demo, tmp_path):
        path = tmp_path / "nested" / "dir" / "state.json"
        demo.service.save(path)
        assert path.exists()
