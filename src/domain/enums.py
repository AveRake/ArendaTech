## @file enums.py
#  @brief Перечисления предметной области «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from enum import Enum


## @brief Роль пользователя
class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMINISTRATOR = "administrator"
    TECHNICIAN = "technician"

    ## @brief Человекочитаемое название роли
    @property
    def title(self) -> str:
        return {
            UserRole.STUDENT: "Студент",
            UserRole.TEACHER: "Преподаватель",
            UserRole.ADMINISTRATOR: "Администратор",
            UserRole.TECHNICIAN: "Техник",
        }[self]


## @brief Статус заявки на аренду
class RequestStatus(str, Enum):
    PENDING = "На рассмотрении"
    APPROVED = "Одобрена"
    REJECTED = "Отклонена"
    ISSUED = "Выдана"
    CLOSED = "Закрыта"


## @brief Статус единицы техники
class UnitStatus(str, Enum):
    AVAILABLE = "Доступна"
    ISSUED = "Выдана"
    IN_REPAIR = "В ремонте"
    WRITTEN_OFF = "Списана"


## @brief Состояние техники при возврате
class ReturnCondition(str, Enum):
    GOOD = "Хорошее"
    DAMAGED = "Повреждена"
    LOST = "Утеряна"


## @brief Основание штрафа
class FineReason(str, Enum):
    OVERDUE = "Просрочка"
    DAMAGE = "Повреждение"
    LOSS = "Утеря"
