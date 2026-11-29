## @file pricing.py
#  @brief Расчёт стоимости аренды «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Каждое скидочное правило — отдельный класс с одним методом.
#  Это снижает цикломатическую сложность по сравнению с ветвлениями
#  в одном методе (см. отчёт ЛР3).

from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence

from .domain.enums import UserRole
from .domain.errors import ValidationError


## @brief Скидки по роли пользователя
ROLE_DISCOUNTS = {
    UserRole.STUDENT: 0.10,
    UserRole.TEACHER: 0.05,
}


## @brief Скидки за длительный срок: (порог суток, доля скидки)
LONG_RENTAL_DISCOUNTS = ((14, 0.10), (7, 0.05))


## @brief Скидка за объём: от трёх единиц
VOLUME_DISCOUNT = (3, 0.03)


## @brief Контекст расчёта скидки
@dataclass(frozen=True)
class PriceContext:
    user: object
    days: int
    units: tuple


## @brief Результат расчёта стоимости
@dataclass(frozen=True)
class PriceBreakdown:
    subtotal: float          ##< Стоимость без скидок
    total: float             ##< Итоговая стоимость
    discount_amount: float   ##< Сумма скидки
    lines: tuple             ##< Применённые правила


## @brief Правило скидки
class DiscountRule:
    name = "Скидка"

    def discount(self, context: PriceContext) -> float:
        raise NotImplementedError

    def describe(self, rate: float) -> str:
        return f"{self.name}: {round(rate * 100)}%"


## @brief Скидка по роли
class RoleDiscount(DiscountRule):
    name = "Скидка по роли"

    def discount(self, context: PriceContext) -> float:
        return ROLE_DISCOUNTS.get(getattr(context.user, "role", None), 0.0)


## @brief Скидка за длительный срок
class LongRentalDiscount(DiscountRule):
    name = "Скидка за длительный срок"

    def discount(self, context: PriceContext) -> float:
        for threshold, rate in LONG_RENTAL_DISCOUNTS:
            if context.days > threshold:
                return rate
        return 0.0


## @brief Скидка за объём заказа
class VolumeDiscount(DiscountRule):
    name = "Скидка за объём"

    def discount(self, context: PriceContext) -> float:
        threshold, rate = VOLUME_DISCOUNT
        return rate if len(context.units) >= threshold else 0.0


## @brief Калькулятор стоимости аренды
class PriceCalculator:
    def __init__(self, rules: Optional[Sequence[DiscountRule]] = None):
        self._rules: List[DiscountRule] = list(rules) if rules is not None else [
            RoleDiscount(), LongRentalDiscount(), VolumeDiscount(),
        ]

    @property
    def rules(self) -> List[DiscountRule]:
        return list(self._rules)

    ## @brief Стоимость без скидок
    def subtotal(self, units: Iterable, days: int) -> float:
        if days < 1:
            raise ValidationError("Срок аренды должен быть не меньше суток")
        return round(sum(unit.model.daily_rate * days for unit in units), 2)

    ## @brief Рассчитать стоимость с учётом всех правил
    #  @param units Единицы техники
    #  @param user Пользователь (может быть None для гостя)
    #  @param days Число суток
    #  @return PriceBreakdown
    def calculate(self, units, user, days: int) -> PriceBreakdown:
        units = tuple(units)
        if not units:
            raise ValidationError("Для расчёта нужна хотя бы одна единица техники")
        if days < 1:
            raise ValidationError("Срок аренды должен быть не меньше суток")
        context = PriceContext(user=user, days=days, units=units)
        subtotal = self.subtotal(units, days)
        multiplier = 1.0
        lines = []
        for rule in self._rules:
            rate = rule.discount(context)
            if rate <= 0:
                continue
            multiplier *= 1.0 - rate
            lines.append(rule.describe(rate))
        total = round(subtotal * multiplier, 2)
        return PriceBreakdown(
            subtotal=subtotal,
            total=total,
            discount_amount=round(subtotal - total, 2),
            lines=tuple(lines),
        )

    ## @brief Строковое описание скидок
    @staticmethod
    def describe(breakdown: PriceBreakdown) -> str:
        if not breakdown.lines:
            return "Без скидок"
        return "; ".join(breakdown.lines)
