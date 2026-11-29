## @file service.py
#  @brief Фасад сервисного слоя «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Фасад только делегирует вызовы сценариям RequestDesk и
#  IssueDesk; данные хранит RentalRegistry, права проверяет require_staff.

from .domain import (
    Category, Employee, EquipmentModel, EquipmentUnit,
    NotificationJournal, RequestStatus, Student, Teacher, UserRole,
)
from .fines import FineCalculator
from .issues import IssueDesk
from .pricing import PriceCalculator
from .registry import RentalRegistry
from .repository import JsonRentalRepository
from .reports import RentalReport
from .requests import RequestDesk


## @brief Сервис аренды техники
class RentalService:
    def __init__(self, pricing=None, fines=None, journal=None,
                 registry=None, repository=None):
        self._registry = registry or RentalRegistry()
        self._journal = journal or NotificationJournal()
        self._pricing = pricing or PriceCalculator()
        self._fines = fines or FineCalculator()
        self._repository = repository
        self._request_desk = RequestDesk(
            self._registry, self._pricing, self._journal
        )
        self._issue_desk = IssueDesk(
            self._registry, self._fines, self._journal
        )

    @property
    def registry(self) -> RentalRegistry:
        return self._registry

    @property
    def journal(self) -> NotificationJournal:
        return self._journal

    @property
    def pricing(self) -> PriceCalculator:
        return self._pricing

    @property
    def repository(self):
        return self._repository

    @repository.setter
    def repository(self, value) -> None:
        self._repository = value

    # --- заявки -------------------------------------------------------
    def create_request(self, user, units, start_date, end_date):
        return self._request_desk.create(user, units, start_date, end_date)

    def approve_request(self, request, employee):
        return self._request_desk.approve(request, employee)

    def reject_request(self, request, employee, reason: str = ""):
        return self._request_desk.reject(request, employee, reason)

    # --- выдачи -------------------------------------------------------
    def issue_equipment(self, request, employee, issue_date=None):
        return self._issue_desk.issue(request, employee, issue_date)

    def return_equipment(self, issue, employee, return_date, condition):
        return self._issue_desk.return_equipment(
            issue, employee, return_date, condition
        )

    # --- отчёты -------------------------------------------------------
    def report(self) -> RentalReport:
        return RentalReport(self._registry)

    # --- настройка каталога -------------------------------------------
    def add_student(self, fio, email, phone, student_id, group, faculty):
        person = Student(
            self._registry.next_id("person"), fio, email, phone,
            student_id, group, faculty,
        )
        return self._registry.add_person(person)

    def add_teacher(self, fio, email, phone, department, position):
        person = Teacher(
            self._registry.next_id("person"), fio, email, phone,
            department, position,
        )
        return self._registry.add_person(person)

    def add_employee(self, fio, email, phone, employee_id,
                     role=UserRole.ADMINISTRATOR):
        person = Employee(
            self._registry.next_id("person"), fio, email, phone,
            employee_id, role,
        )
        return self._registry.add_person(person)

    def add_category(self, name, damage_coefficient=0.5) -> Category:
        existing = {category.id for category in self._registry.categories()}
        return Category(max(existing, default=0) + 1, name,
                        damage_coefficient)

    def add_model(self, name, category, characteristics, daily_rate):
        model = EquipmentModel(
            self._registry.next_id("model"), name, category,
            characteristics, daily_rate,
        )
        return self._registry.add_model(model)

    def add_unit(self, model, inventory_number):
        unit = EquipmentUnit(
            self._registry.next_id("unit"), inventory_number, model
        )
        return self._registry.add_unit(unit)

    # --- сохранение ---------------------------------------------------
    def save(self, path=None):
        repository = self._repository or JsonRentalRepository(
            path or "data/rental_state.json"
        )
        repository.save(self._registry, self._journal)
        return repository

    def load(self, path=None):
        repository = self._repository or JsonRentalRepository(
            path or "data/rental_state.json"
        )
        self._registry, self._journal = repository.load()
        self._request_desk = RequestDesk(
            self._registry, self._pricing, self._journal
        )
        self._issue_desk = IssueDesk(
            self._registry, self._fines, self._journal
        )
        self._repository = repository
        return self

    def status_of(self, request) -> RequestStatus:
        return request.status
