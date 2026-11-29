## @file notification.py
#  @brief Уведомления пользователей
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from datetime import date

from .errors import ValidationError


## @brief Уведомление
class Notification:
    def __init__(self, id: int, message: str, date_value=None, recipient=None):
        if not message or not message.strip():
            raise ValidationError("Текст уведомления не может быть пустым")
        self._id = id            ##< ID уведомления
        self._message = message  ##< Текст
        self._date = date_value or date.today()  ##< Дата
        self._recipient = recipient              ##< Получатель

    @property
    def id(self) -> int:
        return self._id

    @property
    def message(self) -> str:
        return self._message

    @property
    def date(self):
        return self._date

    @property
    def recipient(self):
        return self._recipient

    def get_message(self) -> str:
        return self._message

    def __repr__(self) -> str:
        return f"Notification(#{self._id}, {self._message!r})"


## @brief Журнал уведомлений (заменяет внешний Email/SMS в учебном проекте)
class NotificationJournal:
    def __init__(self):
        self._items = []

    ## @brief Отправить уведомление
    def send(self, message: str, recipient=None, date_value=None) -> Notification:
        notification = Notification(len(self._items) + 1, message,
                                    date_value, recipient)
        self._items.append(notification)
        return notification

    def all(self):
        return list(self._items)

    def for_user(self, user):
        return [item for item in self._items if item.recipient is user]

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)
