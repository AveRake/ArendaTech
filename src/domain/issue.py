## @file issue.py
#  @brief Выдача и возврат техники
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from __future__ import annotations

from datetime import date

from .enums import ReturnCondition
from .errors import ValidationError
from .request import parse_date


## @brief Запись о выдаче техники
class Issue:
    def __init__(self, id: int, request, issue_date):
        self._id = id                        ##< ID выдачи
        self._request = request              ##< Заявка
        self._issue_date = parse_date(issue_date)  ##< Дата выдачи
        self._return_date = None             ##< Дата возврата
        self._condition = None               ##< Состояние при возврате

    @property
    def id(self) -> int:
        return self._id

    @property
    def request(self):
        return self._request

    @property
    def issue_date(self) -> date:
        return self._issue_date

    @property
    def return_date(self):
        return self._return_date

    @property
    def condition(self):
        return self._condition

    @property
    def is_open(self) -> bool:
        return self._return_date is None

    ## @brief Закрыть выдачу при возврате
    def close(self, return_date, condition: ReturnCondition) -> None:
        if not self.is_open:
            raise ValidationError("Выдача уже закрыта")
        return_date = parse_date(return_date)
        if return_date < self._issue_date:
            raise ValidationError("Дата возврата раньше даты выдачи")
        self._return_date = return_date
        self._condition = ReturnCondition(condition)

    ## @brief Число суток просрочки на дату возврата
    def overdue_days(self, return_date=None) -> int:
        check_date = parse_date(return_date) if return_date else self._return_date
        if check_date is None:
            return 0
        return max(0, (check_date - self._request.end_date).days)

    def __repr__(self) -> str:
        state = "open" if self.is_open else "closed"
        return f"Issue(#{self._id}, {state})"
