## @file errors.py
#  @brief Исключения предметной области «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0


## @brief Нарушены правила валидации входных данных
class ValidationError(ValueError):
    pass


## @brief Недопустимый переход статуса заявки
class InvalidTransition(ValueError):
    pass


## @brief Техника недоступна на запрошенный период
class NotAvailableError(RuntimeError):
    pass


## @brief У пользователя недостаточно прав
class AccessDeniedError(PermissionError):
    pass


## @brief Объект не найден
class NotFoundError(LookupError):
    pass
