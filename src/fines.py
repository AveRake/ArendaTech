## @file fines.py
#  @brief Начисление штрафов «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Основания штрафов оформлены правилами (FineRule), а соответствие
#  «состояние возврата -> статус единицы» — таблицей RETURN_UNIT_STATUS.

from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Sequence

from .domain.enums import FineReason, ReturnCondition, UnitStatus
from .domain.errors import ValidationError
from .domain.fine import Fine
from .domain.request import parse_date


## @brief Доля суточной ставки за каждые сутки просрочки
OVERDUE_RATE_PER_DAY = 0.10


## @brief Множитель суточной ставки при утере техники
LOSS_MULTIPLIER = 30.0


## @brief Соответствие состояния возврата и нового статуса единицы
RETURN_UNIT_STATUS = {
    ReturnCondition.GOOD: UnitStatus.AVAILABLE,
    ReturnCondition.DAMAGED: UnitStatus.IN_REPAIR,
    ReturnCondition.LOST: UnitStatus.WRITTEN_OFF,
}


## @brief Контекст расчёта штрафов
@dataclass(frozen=True)
class FineContext:
    request: object
    issue: object
    return_date: date
    condition: ReturnCondition


## @brief Правило начисления штрафа
class FineRule:
    reason = FineReason.DAMAGE
    name = "Правило"

    def amount(self, context: FineContext) -> float:
        raise NotImplementedError


## @brief Штраф за просрочку возврата
class OverdueRule(FineRule):
    reason = FineReason.OVERDUE
    name = "Просрочка возврата"

    def amount(self, context: FineContext) -> float:
        overdue_days = context.issue.overdue_days(context.return_date)
        daily = sum(unit.model.daily_rate for unit in context.request.units)
        return round(daily * OVERDUE_RATE_PER_DAY * overdue_days, 2)


## @brief Штраф за повреждение
class DamageRule(FineRule):
    reason = FineReason.DAMAGE
    name = "Повреждение техники"

    def amount(self, context: FineContext) -> float:
        if context.condition is not ReturnCondition.DAMAGED:
            return 0.0
        return round(sum(
            unit.model.daily_rate * unit.model.category.damage_coefficient
            for unit in context.request.units
        ), 2)


## @brief Штраф за утерю
class LossRule(FineRule):
    reason = FineReason.LOSS
    name = "Утеря техники"

    def amount(self, context: FineContext) -> float:
        if context.condition is not ReturnCondition.LOST:
            return 0.0
        return round(sum(
            unit.model.daily_rate * LOSS_MULTIPLIER
            for unit in context.request.units
        ), 2)


## @brief Калькулятор штрафов
class FineCalculator:
    def __init__(self, rules: Optional[Sequence[FineRule]] = None):
        self._rules: List[FineRule] = list(rules) if rules is not None else [
            OverdueRule(), DamageRule(), LossRule(),
        ]

    @property
    def rules(self) -> List[FineRule]:
        return list(self._rules)

    ## @brief Рассчитать все штрафы по возврату
    #  @return Список Fine (только положительные суммы)
    def calculate(self, context: FineContext) -> List[Fine]:
        fine_models = []
        for rule in self._rules:
            amount = rule.amount(context)
            if amount > 0:
                fine_models.append(Fine(
                    id=0,
                    reason=rule.reason,
                    amount=amount,
                    user=context.request.user,
                    issue=context.issue,
                ))
        return fine_models

    ## @brief Общая сумма штрафов
    def total(self, context: FineContext) -> float:
        return round(sum(fine.amount for fine in self.calculate(context)), 2)
