## @file main.py
#  @brief Точка входа приложения «АрендаТех»
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Запускает демонстрационный сценарий: python -m src.main

from .cli import main as cli_main


## @brief Точка входа
def main(argv=None) -> int:
    return cli_main(argv if argv is not None else ["demo"])


if __name__ == "__main__":
    raise SystemExit(main())
