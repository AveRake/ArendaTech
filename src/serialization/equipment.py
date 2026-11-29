## @file equipment.py
#  @brief Сериализация каталога техники
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from ..domain import Category, EquipmentModel, EquipmentUnit, UnitStatus


def category_to_dict(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "damage_coefficient": category.damage_coefficient,
    }


def category_from_dict(data: dict) -> Category:
    return Category(data["id"], data["name"], data["damage_coefficient"])


def model_to_dict(model: EquipmentModel) -> dict:
    return {
        "id": model.id,
        "name": model.name,
        "category_id": model.category.id,
        "characteristics": model._characteristics,
        "daily_rate": model.daily_rate,
    }


def model_from_dict(data: dict, category: Category) -> EquipmentModel:
    return EquipmentModel(
        data["id"], data["name"], category,
        data["characteristics"], data["daily_rate"],
    )


def unit_to_dict(unit: EquipmentUnit) -> dict:
    return {
        "id": unit.id,
        "inventory_number": unit.inventory_number,
        "model_id": unit.model.id,
        "status": unit.status.value,
    }


def unit_from_dict(data: dict, model: EquipmentModel) -> EquipmentUnit:
    return EquipmentUnit(
        data["id"], data["inventory_number"], model,
        UnitStatus(data["status"]),
    )
