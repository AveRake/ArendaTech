## @file code_metrics.py
#  @brief Анализатор метрик кода для Python-проекта «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Повторяет формулы Visual Studio (Maintainability Index,
#  Cyclomatic Complexity, Depth of Inheritance, Class Coupling) и формат
#  отчёта Metrics.exe. Пороги задаются в CodeMetricsConfig.txt.

from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import math
import sys
import tokenize
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List
from xml.etree import ElementTree as ET

DEFAULT_CONFIG = {
    "CA1501": 3.0,    # глубина наследования
    "CA1502": 10.0,   # цикломатическая сложность метода
    "CA1505": 20.0,   # минимальный индекс сопровождаемости
    "CA1506": 20.0,   # связанность классов
}

MESSAGES = {
    "CA1501": "Избыточная глубина наследования",
    "CA1502": "Избыточная цикломатическая сложность",
    "CA1505": "Код трудно сопровождать",
    "CA1506": "Избыточная связанность классов",
}

KEYWORDS = {
    "if", "elif", "else", "for", "while", "try", "except", "finally",
    "with", "as", "return", "yield", "raise", "assert", "import", "from",
    "def", "class", "lambda", "pass", "break", "continue", "and", "or",
    "not", "in", "is", "None", "True", "False", "async", "await",
    "global", "nonlocal", "del", "match", "case",
}

EXCLUDED_NAMES = {
    "List", "Dict", "Optional", "Sequence", "Tuple", "Set", "Iterable",
    "Protocol", "Callable", "Any", "Union", "Type", "Path", "Enum",
    "Exception", "ValueError", "RuntimeError", "PermissionError",
    "LookupError", "KeyError", "NotImplementedError", "date", "datetime",
}


## @brief Прочитать пороги из конфигурации
def load_config(path: Path | None) -> Dict[str, float]:
    config = dict(DEFAULT_CONFIG)
    if path and path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = line.split(":", 1)
            if key.strip() in config:
                try:
                    config[key.strip()] = float(value.strip())
                except ValueError:
                    continue
    return config


## @brief Оценка объёма Холстеда по потоку токенов
def halstead_volume(source: str) -> float:
    operators, operands = set(), set()
    total_operators = total_operands = 0
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for token in tokens:
            if token.type in (tokenize.COMMENT, tokenize.NL,
                              tokenize.NEWLINE, tokenize.INDENT,
                              tokenize.DEDENT, tokenize.ENCODING,
                              tokenize.ENDMARKER):
                continue
            if token.type == tokenize.OP:
                operators.add(token.string)
                total_operators += 1
            elif token.type == tokenize.NAME and token.string in KEYWORDS:
                operators.add(token.string)
                total_operators += 1
            elif token.type in (tokenize.NAME, tokenize.NUMBER,
                                tokenize.STRING):
                operands.add(token.string)
                total_operands += 1
    except (tokenize.TokenError, IndentationError):
        return 0.0
    unique = len(operators) + len(operands)
    total = total_operators + total_operands
    if unique == 0 or total == 0:
        return 0.0
    return total * math.log2(unique)


## @brief Индекс сопровождаемости по формуле Visual Studio
def maintainability_index(volume: float, complexity: float, sloc: int) -> float:
    if sloc <= 0:
        return 100.0
    score = (171 - 5.2 * math.log(max(volume, 1.0))
             - 0.23 * complexity - 16.2 * math.log(sloc)) * 100 / 171
    return round(max(0.0, min(100.0, score)), 1)


## @brief Зона индекса сопровождаемости
def zone(mi: float) -> str:
    if mi >= 20:
        return "зелёная"
    if mi >= 10:
        return "жёлтая"
    return "красная"


## @brief Подсчёт цикломатической сложности
class ComplexityVisitor(ast.NodeVisitor):
    def __init__(self):
        self.complexity = 1

    def _add(self, node):
        self.complexity += 1
        self.generic_visit(node)

    visit_If = _add
    visit_IfExp = _add
    visit_For = _add
    visit_AsyncFor = _add
    visit_While = _add
    visit_ExceptHandler = _add
    visit_Assert = _add
    visit_MatchCase = _add

    def visit_BoolOp(self, node):
        self.complexity += max(0, len(node.values) - 1)
        self.generic_visit(node)

    def visit_comprehension(self, node):
        self.complexity += 1
        self.generic_visit(node)


## @brief Суммарная сложность фрагмента AST
def complexity_of(node: ast.AST) -> int:
    visitor = ComplexityVisitor()
    for child in ast.iter_child_nodes(node):
        visitor.visit(child)
    return visitor.complexity


## @brief Метрики функции
def function_metrics(node, source: str) -> dict:
    segment = ast.get_source_segment(source, node) or ""
    cc = complexity_of(node)
    sloc = (node.end_lineno - node.lineno + 1) if node.end_lineno else 0
    volume = halstead_volume(segment)
    return {
        "name": node.name,
        "line": node.lineno,
        "sloc": sloc,
        "cc": cc,
        "halstead": round(volume, 1),
        "mi": maintainability_index(volume, cc, sloc),
    }


## @brief Построить карту наследования
def inheritance_map(tree: ast.Module) -> Dict[str, List[str]]:
    result = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    bases.append(base.id)
                elif isinstance(base, ast.Attribute):
                    bases.append(base.attr)
            result[node.name] = bases
    return result


## @brief Глубина наследования класса внутри проекта
def inheritance_depth(name: str, bases_map: Dict[str, List[str]],
                      cache: Dict[str, int] | None = None) -> int:
    cache = cache if cache is not None else {}
    if name in cache:
        return cache[name]
    bases = [base for base in bases_map.get(name, []) if base in bases_map]
    depth = 1 if not bases else 1 + max(
        inheritance_depth(base, bases_map, cache) for base in bases
    )
    cache[name] = depth
    return depth


## @brief Связанность класса (число внешних классов)
def class_coupling(node: ast.ClassDef) -> int:
    names = set()
    for base in node.bases:
        for item in ast.walk(base):
            if isinstance(item, ast.Name):
                names.add(item.id)
    for item in ast.walk(node):
        if isinstance(item, ast.Name) and item.id[:1].isupper():
            names.add(item.id)
        elif isinstance(item, ast.Constant) and isinstance(item.value, type):
            names.add(item.value.__name__)
    names.discard(node.name)
    return len(names - EXCLUDED_NAMES)


## @brief Метрики одного модуля
def analyze_module(path: Path, module_name: str) -> dict:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    lines = source.splitlines()
    comments = 0
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                comments += 1
    except tokenize.TokenError:
        pass
    executable = len({node.lineno for node in ast.walk(tree)
                      if isinstance(node, ast.stmt)})
    functions = [function_metrics(node, source)
                 for node in ast.walk(tree)
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    bases_map = inheritance_map(tree)
    classes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "line": node.lineno,
                "dit": inheritance_depth(node.name, bases_map),
                "coupling": class_coupling(node),
            })
    cc = complexity_of(tree)
    volume = halstead_volume(source)
    return {
        "name": module_name,
        "path": str(path),
        "sloc": len(lines),
        "executable": executable,
        "comments": comments,
        "cc": cc,
        "halstead": round(volume, 1),
        "mi": maintainability_index(volume, cc, len(lines)),
        "zone": zone(maintainability_index(volume, cc, len(lines))),
        "functions": functions,
        "classes": classes,
    }


## @brief Проверить пороги и собрать нарушения
def find_violations(modules: Iterable[dict], config: Dict[str, float]) -> List[dict]:
    violations = []
    for module in modules:
        if module["mi"] < config["CA1505"]:
            violations.append(_violation(
                "CA1505", module["name"],
                module["mi"], config["CA1505"],
            ))
        for function in module["functions"]:
            if function["cc"] > config["CA1502"]:
                violations.append(_violation(
                    "CA1502", f"{module['name']}.{function['name']}",
                    function["cc"], config["CA1502"],
                ))
        for cls in module["classes"]:
            if cls["dit"] > config["CA1501"]:
                violations.append(_violation(
                    "CA1501", f"{module['name']}.{cls['name']}",
                    cls["dit"], config["CA1501"],
                ))
            if cls["coupling"] > config["CA1506"]:
                violations.append(_violation(
                    "CA1506", f"{module['name']}.{cls['name']}",
                    cls["coupling"], config["CA1506"],
                ))
    return violations


def _violation(rule: str, entity: str, value, threshold) -> dict:
    return {
        "rule": rule,
        "entity": entity,
        "value": value,
        "threshold": threshold,
        "message": MESSAGES[rule],
    }


## @brief Обойти каталоги и проанализировать модули
def collect(targets: Iterable[Path], root: Path) -> List[dict]:
    modules = []
    for target in targets:
        if target.is_file() and target.suffix == ".py":
            paths = [target]
        else:
            paths = sorted(target.rglob("*.py"))
        for path in paths:
            if "__pycache__" in path.parts:
                continue
            relative = path.relative_to(root) if path.is_relative_to(root) else path
            name = str(relative.with_suffix("")).replace("/", ".")
            modules.append(analyze_module(path, name))
    return modules


## @brief Сводка по проекту
def summarize(modules: List[dict], violations: List[dict]) -> dict:
    return {
        "modules": len(modules),
        "sloc": sum(module["sloc"] for module in modules),
        "executable": sum(module["executable"] for module in modules),
        "comments": sum(module["comments"] for module in modules),
        "classes": sum(len(module["classes"]) for module in modules),
        "functions": sum(len(module["functions"]) for module in modules),
        "min_mi": min((module["mi"] for module in modules), default=100.0),
        "max_cc": max((function["cc"] for module in modules
                       for function in module["functions"]), default=1),
        "violations": len(violations),
    }


## @brief Записать JSON-отчёт
def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                    encoding="utf-8")


## @brief Записать XML в стиле Metrics.exe
def write_xml(path: Path, payload: dict) -> None:
    root = ET.Element("CodeMetricsReport")
    ET.SubElement(root, "Label").text = payload["label"]
    ET.SubElement(root, "Generated").text = payload["generated"]
    targets = ET.SubElement(root, "Targets")
    target = ET.SubElement(targets, "Target", Name=str(payload["root"]))
    modules = ET.SubElement(target, "Modules")
    for module in payload["modules"]:
        node = ET.SubElement(modules, "Module", Name=module["name"])
        _xml_metrics(node, module)
        for cls in module["classes"]:
            class_node = ET.SubElement(node, "Type", Name=cls["name"])
            _xml_metrics(class_node, cls)
    violations = ET.SubElement(root, "RuleViolations")
    for item in payload["violations"]:
        node = ET.SubElement(violations, "RuleViolation",
                             Rule=item["rule"], Entity=item["entity"])
        ET.SubElement(node, "Value").text = str(item["value"])
        ET.SubElement(node, "Threshold").text = str(item["threshold"])
        ET.SubElement(node, "Message").text = item["message"]
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def _xml_metrics(node, item):
    for key in ("sloc", "executable", "comments", "cc", "halstead", "mi"):
        if key in item:
            ET.SubElement(node, key.capitalize()).text = str(item[key])


## @brief Записать CSV-отчёт
def write_csv(path: Path, payload: dict) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["kind", "module", "entity", "sloc", "cc",
                         "mi", "dit", "coupling"])
        for module in payload["modules"]:
            writer.writerow(["module", module["name"], module["name"],
                             module["sloc"], module["cc"], module["mi"],
                             "", ""])
            for cls in module["classes"]:
                writer.writerow(["class", module["name"], cls["name"],
                                 "", "", "", cls["dit"], cls["coupling"]])
            for function in module["functions"]:
                writer.writerow(["method", module["name"], function["name"],
                                 function["sloc"], function["cc"],
                                 function["mi"], "", ""])


## @brief Записать Markdown-отчёт
def write_markdown(path: Path, payload: dict) -> None:
    summary = payload["summary"]
    lines = [
        f"# Метрики кода — {payload['label']}",
        "",
        f"Модулей: {summary['modules']}, SLOC: {summary['sloc']}, "
        f"классов: {summary['classes']}, функций: {summary['functions']}.",
        f"Минимальный MI: {summary['min_mi']}, "
        f"максимальная CC: {summary['max_cc']}, "
        f"нарушений: {summary['violations']}.",
        "",
        "| Модуль | SLOC | CC | MI | Зона |",
        "|---|---:|---:|---:|---|",
    ]
    for module in payload["modules"]:
        lines.append(
            f"| {module['name']} | {module['sloc']} | {module['cc']} | "
            f"{module['mi']} | {module['zone']} |"
        )
    if payload["violations"]:
        lines += ["", "## Нарушения", "",
                  "| Правило | Сущность | Значение | Порог |",
                  "|---|---|---:|---:|"]
        for item in payload["violations"]:
            lines.append(
                f"| {item['rule']} | {item['entity']} | "
                f"{item['value']} | {item['threshold']} |"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


## @brief Точка входа анализатора
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Метрики кода «АрендаТех»")
    parser.add_argument("targets", nargs="+", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out-dir", type=Path, default=Path("metrics/reports"))
    parser.add_argument("--label", default="code-metrics")
    parser.add_argument("--config", type=Path,
                        default=Path(__file__).with_name("CodeMetricsConfig.txt"))
    parser.add_argument("--fail-on-violation", action="store_true")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    modules = collect(args.targets, args.root.resolve())
    violations = find_violations(modules, config)
    payload = {
        "label": args.label,
        "generated": datetime.now().isoformat(timespec="seconds"),
        "root": str(args.root.resolve()),
        "config": config,
        "summary": summarize(modules, violations),
        "modules": modules,
        "violations": violations,
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    base = args.out_dir / f"code-metrics-{args.label}"
    write_json(Path(f"{base}.json"), payload)
    write_xml(Path(f"{base}.xml"), payload)
    write_csv(Path(f"{base}.csv"), payload)
    write_markdown(Path(f"{base}.md"), payload)

    summary = payload["summary"]
    print(f"Модулей: {summary['modules']}, SLOC: {summary['sloc']}, "
          f"нарушений: {summary['violations']}")
    print(f"Минимальный MI: {summary['min_mi']}, "
          f"максимальная CC: {summary['max_cc']}")
    for item in violations:
        print(f"  {item['rule']}: {item['entity']} = {item['value']} "
              f"(порог {item['threshold']})")
    print(f"Отчёты: {args.out_dir}/{base.name}.json|xml|csv|md")
    return 1 if args.fail_on_violation and violations else 0


if __name__ == "__main__":
    sys.exit(main())
