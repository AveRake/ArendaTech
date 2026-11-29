## @file equipment.py
#  @brief Каталог техники «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

from .enums import ReturnCondition, UnitStatus
from .errors import ValidationError


## @brief Категория техники
class Category:
    ## @brief Конструктор
    #  @param id Идентификатор
    #  @param name Название
    #  @param damage_coefficient Коэффициент ущерба при повреждении
    def __init__(self, id: int, name: str, damage_coefficient: float = 0.5):
        if not name or not name.strip():
            raise ValidationError("Название категории не может быть пустым")
        if damage_coefficient < 0:
            raise ValidationError("Коэффициент ущерба не может быть отрицательным")
        self._id = id                            ##< ID категории
        self._name = name                        ##< Название
        self._damage_coefficient = damage_coefficient  ##< Коэффициент ущерба

    @property
    def id(self) -> int:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def damage_coefficient(self) -> float:
        return self._damage_coefficient

    def get_name(self) -> str:
        return self._name


## @brief Модель техники
class EquipmentModel:
    def __init__(self, id: int, name: str, category: Category,
                 characteristics: str, daily_rate: float):
        if not name or not name.strip():
            raise ValidationError("Название модели не может быть пустым")
        if daily_rate <= 0:
            raise ValidationError("Стоимость аренды должна быть положительной")
        self._id = id                            ##< ID модели
        self._name = name                        ##< Название
        self._category = category                ##< Категория
        self._characteristics = characteristics  ##< Характеристики
        self._daily_rate = daily_rate            ##< Стоимость в сутки

    @property
    def id(self) -> int:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def category(self) -> Category:
        return self._category

    @property
    def daily_rate(self) -> float:
        return self._daily_rate

    def get_daily_rate(self) -> float:
        return self._daily_rate

    def get_name(self) -> str:
        return self._name


## @brief Единица техники (конкретный инвентарный объект)
class EquipmentUnit:
    def __init__(self, id: int, inventory_number: str, model: EquipmentModel,
                 status: UnitStatus = UnitStatus.AVAILABLE):
        if not inventory_number or not inventory_number.strip():
            raise ValidationError("Инвентарный номер не может быть пустым")
        self._id = id                              ##< ID единицы
        self._inventory_number = inventory_number  ##< Инвентарный номер
        self._model = model                        ##< Модель
        self._status = UnitStatus(status)          ##< Статус

    @property
    def id(self) -> int:
        return self._id

    @property
    def inventory_number(self) -> str:
        return self._inventory_number

    @property
    def model(self) -> EquipmentModel:
        return self._model

    @property
    def status(self) -> UnitStatus:
        return self._status

    def is_available(self) -> bool:
        return self._status is UnitStatus.AVAILABLE

    def get_inventory_number(self) -> str:
        return self._inventory_number

    ## @brief Отметить выдачу единицы
    def mark_issued(self) -> None:
        if not self.is_available():
            raise ValidationError(f"Единица {self._inventory_number} недоступна")
        self._status = UnitStatus.ISSUED

    ## @brief Применить результат возврата к статусу единицы
    #  @param condition Состояние техники при возврате
    def apply_return(self, condition: ReturnCondition) -> None:
        mapping = {
            ReturnCondition.GOOD: UnitStatus.AVAILABLE,
            ReturnCondition.DAMAGED: UnitStatus.IN_REPAIR,
            ReturnCondition.LOST: UnitStatus.WRITTEN_OFF,
        }
        self._status = mapping[ReturnCondition(condition)]

    ## @brief Изменить статус вручную (ремонт, списание)
    def set_status(self, status: UnitStatus) -> None:
        self._status = UnitStatus(status)

    def __repr__(self) -> str:
        return f"EquipmentUnit({self._inventory_number}, {self._status.value})"
