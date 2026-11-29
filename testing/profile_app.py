## @file profile_app.py
#  @brief Профилирование расчёта стоимости и демонстрационного сценария
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import argparse
import cProfile
import io
import pstats
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.demo import build_demo_service
from src.pricing import PriceCalculator


## @brief Профилировать расчёт стоимости
def profile_pricing(iterations: int) -> dict:
    service = build_demo_service()
    people = service.demo_people
    unit = service.demo_units["laptop"]
    calculator = PriceCalculator()
    checksum = 0.0

    def run():
        nonlocal checksum
        for index in range(iterations):
            days = index % 30 + 1
            user = people["student"] if index % 2 == 0 else people["teacher"]
            checksum += calculator.calculate([unit], user, days).total

    profiler = cProfile.Profile()
    profiler.enable()
    run()
    profiler.disable()
    stats = pstats.Stats(profiler)
    return {
        "iterations": iterations,
        "checksum": round(checksum, 2),
        "total_calls": stats.total_calls,
        "profile_time_s": round(stats.total_tt, 3),
        "stats": stats,
    }


## @brief Текстовый отчёт профайлера
def render_stats(stats, limit=12) -> str:
    stream = io.StringIO()
    stats.stream = stream
    stats.sort_stats("cumulative").print_stats(limit)
    return stream.getvalue()


## @brief Точка входа
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Профилирование «АрендаТех»")
    parser.add_argument("--scenario", choices=("pricing", "demo"),
                        default="pricing")
    parser.add_argument("--iterations", type=int, default=100000)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    if args.scenario == "pricing":
        result = profile_pricing(args.iterations)
        result["stats"].dump_stats(args.out / "lab5_profile_pricing.pstats")
        text = (
            f"Итераций: {result['iterations']}\n"
            f"Всего вызовов: {result['total_calls']}\n"
            f"Время профиля: {result['profile_time_s']} с\n"
            f"Контрольная сумма: {result['checksum']}\n\n"
            + render_stats(result["stats"])
        )
        (args.out / "lab5_profile_pricing.txt").write_text(text,
                                                           encoding="utf-8")
        print(text.split("\n\n")[0])
        return 0

    service = build_demo_service()
    profiler = cProfile.Profile()
    profiler.enable()
    from src.demo import run_demo
    run_demo()
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.dump_stats(args.out / "lab5_profile_demo.pstats")
    (args.out / "lab5_profile_demo.txt").write_text(
        render_stats(stats), encoding="utf-8"
    )
    print("Профиль демонстрационного сценария сохранён")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
