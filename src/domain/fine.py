## @file fine.py
#  @brief Штрафы пользователей
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from .enums import FineReason
from .errors import ValidationError


## @brief Штраф
class Fine:
    def __init__(self, id: int, reason: FineReason, amount: float,
                 user=None, issue=None):
        if amount < 0:
            raise ValidationError("Сумма штрафа не может быть отрицательной")
        self._id = id                  ##< ID штрафа
        self._reason = FineReason(reason)  ##< Основание
        self._amount = round(float(amount), 2)  ##< Сумма
        self._user = user              ##< Пользователь
        self._issue = issue            ##< Связанная выдача
        self._paid = False             ##< Признак оплаты

    @property
    def id(self) -> int:
        return self._id

    @property
    def reason(self) -> FineReason:
        return self._reason

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def user(self):
        return self._user

    @property
    def issue(self):
        return self._issue

    @property
    def paid(self) -> bool:
        return self._paid

    def pay(self) -> None:
        self._paid = True

    def get_amount(self) -> float:
        return self._amount

    def __repr__(self) -> str:
        return f"Fine(#{self._id}, {self._reason.value}, {self._amount})"
