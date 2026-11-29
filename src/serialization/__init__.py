## @file __init__.py
#  @brief Пакет сериализации «АрендаТех»
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from .state import STATE_VERSION, dump_state, load_state

__all__ = ["STATE_VERSION", "dump_state", "load_state"]
