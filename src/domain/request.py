## @file request.py
#  @brief Заявка на аренду техники
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable, List, Optional

from .enums import RequestStatus
from .errors import InvalidTransition, ValidationError

MAX_RENTAL_DAYS = 30


## @brief Привести дату к типу date
#  @param value date или строка ISO (YYYY-MM-DD)
def parse_date(value) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValidationError(f"Некорректная дата: {value}") from exc
    raise ValidationError("Дата должна быть задана строкой ISO или date")


## @brief Допустимые переходы статусов заявки
ALLOWED_TRANSITIONS = {
    RequestStatus.PENDING: (RequestStatus.APPROVED, RequestStatus.REJECTED),
    RequestStatus.APPROVED: (RequestStatus.ISSUED,),
    RequestStatus.ISSUED: (RequestStatus.CLOSED,),
    RequestStatus.REJECTED: (),
    RequestStatus.CLOSED: (),
}


## @brief Заявка на аренду
class Request:
    ## @brief Конструктор
    #  @param id Номер заявки
    #  @param user Заявитель
    #  @param units Список единиц техники
    #  @param start_date Дата начала (включительно)
    #  @param end_date Дата окончания (не включительно)
    #  @param status Начальный статус
    #  @param price Результат расчёта стоимости
    def __init__(self, id: int, user, units: Iterable, start_date, end_date,
                 status: RequestStatus = RequestStatus.PENDING, price=None):
        self._units: List = list(units)
        if not self._units:
            raise ValidationError("Заявка должна содержать хотя бы одну единицу техники")
        if len({unit.id for unit in self._units}) != len(self._units):
            raise ValidationError("Единицы техники в заявке не должны повторяться")
        self._start_date = parse_date(start_date)
        self._end_date = parse_date(end_date)
        if self._start_date >= self._end_date:
            raise ValidationError("Дата начала должна быть раньше даты окончания")
        if (self._end_date - self._start_date).days > MAX_RENTAL_DAYS:
            raise ValidationError(
                f"Максимальный срок аренды — {MAX_RENTAL_DAYS} суток"
            )
        self._id = id            ##< Номер заявки
        self._user = user        ##< Заявитель
        self._status = RequestStatus(status)  ##< Статус
        self._price = price      ##< Расчёт стоимости
        self._reject_reason = ""

    @property
    def id(self) -> int:
        return self._id

    @property
    def user(self):
        return self._user

    @property
    def units(self) -> List:
        return list(self._units)

    @property
    def start_date(self) -> date:
        return self._start_date

    @property
    def end_date(self) -> date:
        return self._end_date

    @property
    def status(self) -> RequestStatus:
        return self._status

    @property
    def price(self):
        return self._price

    @property
    def reject_reason(self) -> str:
        return self._reject_reason

    @property
    def days(self) -> int:
        return (self._end_date - self._start_date).days

    ## @brief Перейти в новый статус по правилам жизненного цикла
    #  @param target Целевой статус
    def transition(self, target: RequestStatus) -> None:
        target = RequestStatus(target)
        if target not in ALLOWED_TRANSITIONS[self._status]:
            raise InvalidTransition(
                f"Недопустимый переход {self._status.value} -> {target.value}"
            )
        self._status = target

    def approve(self) -> None:
        self.transition(RequestStatus.APPROVED)

    def reject(self, reason: str = "") -> None:
        self.transition(RequestStatus.REJECTED)
        self._reject_reason = reason

    ## @brief Проверить пересечение с интервалом [start, end)
    #  @details Интервал полуоткрытый, поэтому смежные периоды
    #  (возврат 5-го и выдача 5-го) не считаются пересечением.
    def overlaps(self, start, end) -> bool:
        start = parse_date(start)
        end = parse_date(end)
        return self._start_date < end and start < self._end_date

    ## @brief Сериализуемый статус
    def __repr__(self) -> str:
        return f"Request(#{self._id}, {self._status.value})"


## @brief Проверить, что интервал аренды корректен
def validate_period(start_date, end_date) -> None:
    start = parse_date(start_date)
    end = parse_date(end_date)
    if start >= end:
        raise ValidationError("Дата начала должна быть раньше даты окончания")
    if end - start > timedelta(days=MAX_RENTAL_DAYS):
        raise ValidationError(f"Максимальный срок аренды — {MAX_RENTAL_DAYS} суток")


## @brief Оставить только активные заявки, занимающие единицу техники
def reserving_requests(requests: Iterable[Request]) -> List[Request]:
    active = (RequestStatus.PENDING, RequestStatus.APPROVED, RequestStatus.ISSUED)
    return [request for request in requests if request.status in active]
