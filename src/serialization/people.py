## @file people.py
#  @brief Сериализация пользователей
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from ..domain import Employee, Guest, Person, Student, Teacher, UserRole
from ..domain.errors import ValidationError


## @brief Пользователь -> словарь
def person_to_dict(person: Person) -> dict:
    data = {
        "type": type(person).__name__,
        "id": person.id,
        "fio": person.get_fio(),
        "email": person.get_email(),
        "phone": person.phone,
        "role": person.role.value if person.role else "guest",
    }
    if isinstance(person, Student):
        data.update({
            "student_id": person._student_id,
            "group": person._group,
            "faculty": person._faculty,
        })
    elif isinstance(person, Teacher):
        data.update({
            "department": person._department,
            "position": person._position,
        })
    elif isinstance(person, Employee):
        data["employee_id"] = person.get_employee_id()
    return data


## @brief Словарь -> пользователь
def person_from_dict(data: dict) -> Person:
    kind = data["type"]
    common = (data["id"], data["fio"], data["email"], data["phone"])
    if kind == "Student":
        return Student(*common, data["student_id"], data["group"],
                       data["faculty"])
    if kind == "Teacher":
        return Teacher(*common, data["department"], data["position"])
    if kind == "Employee":
        return Employee(*common, data["employee_id"],
                        UserRole(data.get("role", "administrator")))
    if kind == "Guest":
        return Guest(*common)
    raise ValidationError(f"Неизвестный тип пользователя: {kind}")
