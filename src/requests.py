## @file requests.py
#  @brief Сценарии работы с заявками
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from .domain import (
    EquipmentUnit, Request, RequestStatus, ValidationError,
    NotAvailableError, reserving_requests, validate_period,
)
from .pricing import PriceCalculator
from .registry import RentalRegistry
from .security import require_staff


## @brief Сценарии оформления и обработки заявок
class RequestDesk:
    def __init__(self, registry: RentalRegistry, pricing: PriceCalculator,
                 journal):
        self._registry = registry
        self._pricing = pricing
        self._journal = journal

    ## @brief Оформить заявку на аренду
    #  @param user Заявитель
    #  @param units Единицы техники
    #  @param start_date Дата начала
    #  @param end_date Дата окончания (не включается в период)
    #  @return Созданная заявка в статусе «На рассмотрении»
    def create(self, user, units, start_date, end_date) -> Request:
        if user is None:
            raise ValidationError("Заявка должна быть связана с пользователем")
        units = list(units)
        if not units:
            raise ValidationError("Выберите хотя бы одну единицу техники")
        validate_period(start_date, end_date)
        self._ensure_available(units, start_date, end_date)

        request = Request(
            self._registry.next_id("request"), user, units,
            start_date, end_date,
        )
        request._price = self._pricing.calculate(units, user, request.days)
        self._registry.add_request(request)
        self._journal.send(
            f"Заявка №{request.id} создана, стоимость "
            f"{request.price.total:.2f} ₽",
            user,
        )
        return request

    ## @brief Согласовать заявку
    def approve(self, request: Request, employee) -> Request:
        require_staff(employee)
        request.transition(RequestStatus.APPROVED)
        self._journal.send(
            f"Заявка №{request.id} одобрена", request.user
        )
        return request

    ## @brief Отклонить заявку
    def reject(self, request: Request, employee, reason: str = "") -> Request:
        require_staff(employee)
        request.reject(reason)
        suffix = f": {reason}" if reason else ""
        self._journal.send(
            f"Заявка №{request.id} отклонена{suffix}", request.user
        )
        return request

    def _ensure_available(self, units, start_date, end_date) -> None:
        for unit in units:
            if not isinstance(unit, EquipmentUnit):
                raise ValidationError("Ожидалась единица техники")
            if not unit.is_available():
                raise NotAvailableError(
                    f"Единица {unit.inventory_number} недоступна "
                    f"({unit.status.value})"
                )
            for existing in reserving_requests(self._registry.requests()):
                if unit in existing.units and existing.overlaps(start_date, end_date):
                    raise NotAvailableError(
                        f"Единица {unit.inventory_number} занята "
                        f"заявкой №{existing.id} на выбранный период"
                    )
