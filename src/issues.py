## @file issues.py
#  @brief Сценарии выдачи и возврата техники
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from datetime import date

from .domain import (
    Fine, InvalidTransition, Issue, NotAvailableError, RequestStatus,
    ReturnCondition, ValidationError,
)
from .domain.request import parse_date
from .fines import FineCalculator, FineContext
from .registry import RentalRegistry
from .security import require_staff


## @brief Сценарии выдачи и возврата
class IssueDesk:
    def __init__(self, registry: RentalRegistry, fines: FineCalculator,
                 journal):
        self._registry = registry
        self._fines = fines
        self._journal = journal

    ## @brief Выдать одобренную технику
    def issue(self, request, employee, issue_date=None) -> Issue:
        require_staff(employee)
        if request.status is not RequestStatus.APPROVED:
            raise InvalidTransition(
                f"Выдать можно только одобренную заявку "
                f"(текущий статус: {request.status.value})"
            )
        issue_date = parse_date(issue_date) if issue_date else date.today()
        if issue_date < request.start_date:
            raise ValidationError("Дата выдачи раньше начала аренды")
        for unit in request.units:
            if not unit.is_available():
                raise NotAvailableError(
                    f"Единица {unit.inventory_number} недоступна"
                )

        request.transition(RequestStatus.ISSUED)
        for unit in request.units:
            unit.mark_issued()
        issue = Issue(self._registry.next_id("issue"), request, issue_date)
        self._registry.add_issue(issue)
        self._journal.send(
            f"Техника по заявке №{request.id} выдана {issue_date.isoformat()}",
            request.user,
        )
        return issue

    ## @brief Принять возврат, начислить штрафы и закрыть заявку
    #  @return Список начисленных штрафов
    def return_equipment(self, issue: Issue, employee, return_date,
                         condition: ReturnCondition):
        require_staff(employee)
        if not issue.is_open:
            raise ValidationError("Выдача уже закрыта")
        return_date = parse_date(return_date)
        condition = ReturnCondition(condition)
        context = FineContext(
            request=issue.request,
            issue=issue,
            return_date=return_date,
            condition=condition,
        )
        fines = []
        for calculated in self._fines.calculate(context):
            fine = Fine(
                self._registry.next_id("fine"), calculated.reason,
                calculated.amount, calculated.user, issue,
            )
            fines.append(self._registry.add_fine(fine))

        issue.close(return_date, condition)
        for unit in issue.request.units:
            unit.apply_return(condition)
        issue.request.transition(RequestStatus.CLOSED)

        total = round(sum(fine.amount for fine in fines), 2)
        suffix = f", штрафы: {total:.2f} ₽" if fines else ", без штрафов"
        self._journal.send(
            f"Заявка №{issue.request.id} закрыта {return_date.isoformat()}{suffix}",
            issue.request.user,
        )
        return fines
