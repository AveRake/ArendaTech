## @file __init__.py
#  @brief Пакет предметной области «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Пакет разбит по зонам ответственности: перечисления, исключения,
#  пользователи, техника, заявки, выдачи, штрафы, уведомления.

from .enums import (
    UserRole, RequestStatus, UnitStatus, ReturnCondition, FineReason,
)
from .errors import (
    ValidationError, InvalidTransition, NotAvailableError,
    AccessDeniedError, NotFoundError,
)
from .people import Person, Student, Teacher, Guest, Employee
from .equipment import Category, EquipmentModel, EquipmentUnit
from .request import (
    Request, ALLOWED_TRANSITIONS, MAX_RENTAL_DAYS,
    parse_date, validate_period, reserving_requests,
)
from .issue import Issue
from .fine import Fine
from .notification import Notification, NotificationJournal

__all__ = [
    "UserRole", "RequestStatus", "UnitStatus", "ReturnCondition", "FineReason",
    "ValidationError", "InvalidTransition", "NotAvailableError",
    "AccessDeniedError", "NotFoundError",
    "Person", "Student", "Teacher", "Guest", "Employee",
    "Category", "EquipmentModel", "EquipmentUnit",
    "Request", "ALLOWED_TRANSITIONS", "MAX_RENTAL_DAYS",
    "parse_date", "validate_period", "reserving_requests",
    "Issue", "Fine", "Notification", "NotificationJournal",
]
