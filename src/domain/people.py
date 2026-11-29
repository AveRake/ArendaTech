## @file people.py
#  @brief Пользователи системы «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Иерархия пользователей плоская: Person -> Student/Teacher/Employee.
#  Административные и технические роли различаются значением UserRole,
#  а не отдельными классами (исправление замечания CA1501 из ЛР3).

from .enums import UserRole
from .errors import ValidationError


## @brief Базовый класс пользователя
class Person:
    ## @brief Конструктор
    #  @param id Уникальный идентификатор
    #  @param fio ФИО
    #  @param email Электронная почта
    #  @param phone Телефон
    def __init__(self, id: int, fio: str, email: str, phone: str):
        if not fio or not fio.strip():
            raise ValidationError("ФИО не может быть пустым")
        if not email or "@" not in email:
            raise ValidationError("Некорректный email")
        self._id = id            ##< Идентификатор
        self._fio = fio          ##< ФИО
        self._email = email      ##< Email
        self._phone = phone      ##< Телефон

    @property
    def id(self) -> int:
        return self._id

    @property
    def role(self):
        return None

    ## @brief Получить ФИО
    def get_fio(self) -> str:
        return self._fio

    ## @brief Получить email
    def get_email(self) -> str:
        return self._email

    ## @brief Изменить email
    #  @param email Новый email
    #  @return True, если успешно
    def set_email(self, email: str) -> bool:
        if not email or "@" not in email:
            return False
        self._email = email
        return True

    @property
    def phone(self) -> str:
        return self._phone

    def __str__(self) -> str:
        role = self.role.title if self.role else "Пользователь"
        return f"{self._fio} ({role})"

    def __repr__(self) -> str:
        return f"Person(id={self._id}, fio={self._fio!r})"


## @brief Студент
class Student(Person):
    def __init__(self, id: int, fio: str, email: str, phone: str,
                 student_id: str, group: str, faculty: str):
        super().__init__(id, fio, email, phone)
        self._student_id = student_id  ##< Номер студенческого
        self._group = group            ##< Группа
        self._faculty = faculty        ##< Факультет

    @property
    def role(self) -> UserRole:
        return UserRole.STUDENT

    def get_group(self) -> str:
        return self._group

    @property
    def faculty(self) -> str:
        return self._faculty


## @brief Преподаватель
class Teacher(Person):
    def __init__(self, id: int, fio: str, email: str, phone: str,
                 department: str, position: str):
        super().__init__(id, fio, email, phone)
        self._department = department  ##< Кафедра
        self._position = position      ##< Должность

    @property
    def role(self) -> UserRole:
        return UserRole.TEACHER

    def get_department(self) -> str:
        return self._department


## @brief Гость без учётной записи (для расчёта стоимости без скидки по роли)
class Guest(Person):
    def __init__(self, id: int, fio: str = "Гость", email: str = "guest@example.com",
                 phone: str = ""):
        super().__init__(id, fio, email, phone)

    @property
    def role(self):
        return None

    def __str__(self) -> str:
        return f"{self._fio} (Гость)"


## @brief Сотрудник пункта выдачи (администратор или техник)
#  @details Роль задаётся перечислением UserRole; отдельные классы
#  Administrator и Technician не нужны.
class Employee(Person):
    def __init__(self, id: int, fio: str, email: str, phone: str,
                 employee_id: str, role: UserRole = UserRole.ADMINISTRATOR):
        if role not in (UserRole.ADMINISTRATOR, UserRole.TECHNICIAN):
            raise ValidationError(f"Роль «{role}» не является ролью сотрудника")
        super().__init__(id, fio, email, phone)
        self._employee_id = employee_id  ##< Табельный номер
        self._role = role                ##< Роль сотрудника

    @property
    def role(self) -> UserRole:
        return self._role

    def get_employee_id(self) -> str:
        return self._employee_id
