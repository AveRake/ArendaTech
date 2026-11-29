## @file build_charts.py
#  @brief Диаграммы для отчёта ЛР5
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 1.0

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#c9d3df",
    "axes.labelcolor": "#16202b",
    "text.color": "#16202b",
    "xtick.color": "#677585",
    "ytick.color": "#677585",
})
INK = "#1f4e8c"
ACCENT = "#c9a227"
GOOD = "#1d7a4c"
WARN = "#c9a227"
BAD = "#b3261e"


def short(name: str) -> str:
    return name.replace("src.", "").replace("web.", "web.")


def metrics_chart():
    data = json.loads((ROOT / "metrics/reports/v2.0/"
                       "code-metrics-v2.0.json").read_text(encoding="utf-8"))
    modules = sorted(data["modules"], key=lambda item: item["mi"])[:14]
    functions = sorted(
        ({"name": f"{m['name']}.{fn['name']}", "cc": fn["cc"]}
         for m in data["modules"] for fn in m["functions"]),
        key=lambda item: item["cc"], reverse=True,
    )[:10]

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4))
    colors = [GOOD if m["mi"] >= 20 else WARN if m["mi"] >= 10 else BAD
              for m in modules]
    left.barh([short(m["name"]) for m in modules],
              [m["mi"] for m in modules], color=colors, height=0.62)
    left.axvline(20, color=WARN, linestyle="--", linewidth=1)
    left.set_title("Индекс сопровождаемости (MI), худшие модули")
    left.set_xlabel("MI, порог 20")
    left.invert_yaxis()
    left.set_xlim(0, 60)
    left.grid(axis="x", alpha=0.2)

    right.barh([short(f["name"]) for f in functions],
               [f["cc"] for f in functions], color=INK, height=0.62)
    right.axvline(10, color=BAD, linestyle="--", linewidth=1)
    right.set_title("Цикломатическая сложность методов, топ-10")
    right.set_xlabel("CC, порог 10")
    right.invert_yaxis()
    right.set_xlim(0, 12)
    right.grid(axis="x", alpha=0.2)
    figure.tight_layout()
    figure.savefig(RESULTS / "lab5_metrics_chart.png", dpi=170)
    plt.close(figure)


def coverage_chart():
    data = json.loads((RESULTS / "lab5_coverage.json").read_text(encoding="utf-8"))
    wanted = {
        "src/pricing.py": "pricing",
        "src/fines.py": "fines",
        "src/requests.py": "requests",
        "src/issues.py": "issues",
        "src/reports.py": "reports",
        "src/domain/request.py": "domain.request",
        "src/domain/equipment.py": "domain.equipment",
        "web/application.py": "web.application",
        "src/serialization/state.py": "serialization.state",
    }
    values = []
    for path, item in data["files"].items():
        normalized = path.replace(str(ROOT) + "/", "")
        if normalized in wanted:
            values.append((wanted[normalized], item["summary"]["percent_covered"]))
    values.sort(key=lambda pair: pair[1])

    figure, axis = plt.subplots(figsize=(9, 3.6))
    bars = axis.barh([name for name, _ in values], [value for _, value in values],
                     color=INK, height=0.6)
    for bar, (_, value) in zip(bars, values):
        axis.text(value + 0.7, bar.get_y() + bar.get_height() / 2,
                  f"{value:.0f}%", va="center", fontsize=9, color="#16202b")
    axis.axvline(data["totals"]["percent_covered"], color=ACCENT,
                 linestyle="--", linewidth=1.2,
                 label=f"всего {data['totals']['percent_covered']:.0f}%")
    axis.set_xlim(0, 108)
    axis.set_xlabel("Покрытие ветвей и строк, %")
    axis.set_title("Покрытие тестами ключевых модулей")
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22))
    axis.grid(axis="x", alpha=0.2)
    figure.tight_layout()
    figure.savefig(RESULTS / "lab5_coverage_chart.png", dpi=170)
    plt.close(figure)


def performance_chart():
    data = json.loads((RESULTS / "lab5_web_performance.json")
                      .read_text(encoding="utf-8"))
    labels = ["GET /", "POST /api/requests", "Полный сценарий"]
    avg = [data["get_avg_ms"], data["post_avg_ms"], data["total_avg_ms"]]
    p95 = [data["get_p95_ms"], data["post_p95_ms"], data["total_p95_ms"]]
    p99 = [data["get_p99_ms"], data["post_p99_ms"], data["total_p99_ms"]]

    figure, axis = plt.subplots(figsize=(8.5, 3.4))
    x = range(len(labels))
    width = 0.26
    for offset, values, title, color in (
        (-width, avg, "среднее", INK),
        (0, p95, "p95", ACCENT),
        (width, p99, "p99", BAD),
    ):
        bars = axis.bar([i + offset for i in x], values, width,
                        label=title, color=color)
        axis.bar_label(bars, fmt="%.0f", padding=2, fontsize=8)
    axis.set_xticks(list(x))
    axis.set_xticklabels(labels)
    axis.set_ylabel("Время, мс")
    axis.set_title("Время отклика веб-адаптера: 240 пользователей, 20 потоков")
    axis.legend()
    axis.grid(axis="y", alpha=0.2)
    figure.tight_layout()
    figure.savefig(RESULTS / "lab5_performance_chart.png", dpi=170)
    plt.close(figure)


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    metrics_chart()
    coverage_chart()
    performance_chart()
    print("Диаграммы сохранены в results/")
