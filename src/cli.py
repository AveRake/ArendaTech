## @file cli.py
#  @brief Интерфейс командной строки «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0

import argparse
import sys

from .demo import run_demo
from .service import RentalService


## @brief Команда demo: полный демонстрационный сценарий
def command_demo(_args) -> int:
    return run_demo()


## @brief Команда report: отчёт по сохранённому состоянию
def command_report(args) -> int:
    service = RentalService().load(args.state)
    print(service.report().to_text())
    return 0


## @brief Команда catalog: каталог моделей и единиц
def command_catalog(args) -> int:
    service = RentalService().load(args.state)
    for model in service.registry.models():
        units = service.registry.units_of_model(model.id)
        available = sum(1 for unit in units if unit.is_available())
        print(f"[{model.id}] {model.name} — {model.daily_rate:.2f} ₽/сут., "
              f"доступно {available} из {len(units)}")
    return 0


## @brief Точка входа CLI
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arenda", description="ПК «АрендаТех» — аренда техники для вуза"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="демонстрационный сценарий")
    demo.set_defaults(func=command_demo)

    report = subparsers.add_parser("report", help="сводный отчёт")
    report.add_argument("--state", default="data/demo_state.json")
    report.set_defaults(func=command_report)

    catalog = subparsers.add_parser("catalog", help="каталог техники")
    catalog.add_argument("--state", default="data/demo_state.json")
    catalog.set_defaults(func=command_catalog)
    return parser


## @brief Точка входа
def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
