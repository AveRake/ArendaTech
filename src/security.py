## @file security.py
#  @brief Проверка прав доступа «АрендаТех»
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from .domain import Employee, UserRole
from .domain.errors import AccessDeniedError

STAFF_ROLES = (UserRole.ADMINISTRATOR, UserRole.TECHNICIAN)


## @brief Проверить, что пользователь является сотрудником пункта выдачи
def require_staff(user) -> Employee:
    if not isinstance(user, Employee) or user.role not in STAFF_ROLES:
        raise AccessDeniedError("Действие доступно только сотруднику пункта выдачи")
    return user
