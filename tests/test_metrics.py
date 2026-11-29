## @file test_metrics.py
#  @brief Тесты анализатора метрик кода
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import ast
import json

from metrics import code_metrics as cm


def test_maintainability_index_range():
    assert 0 <= cm.maintainability_index(100, 5, 50) <= 100
    assert cm.maintainability_index(1, 1, 1) > 50


def test_zone_boundaries():
    assert cm.zone(20) == "зелёная"
    assert cm.zone(10) == "жёлтая"
    assert cm.zone(9.9) == "красная"


def test_complexity_simple_function():
    tree = ast.parse("def f(x):\n    if x:\n        return 1\n    return 0\n")
    assert cm.complexity_of(tree) == 2


def test_complexity_boolean_and_loops():
    source = (
        "def f(items):\n"
        "    total = 0\n"
        "    for item in items:\n"
        "        if item and item > 0:\n"
        "            total += item\n"
        "    return total\n"
    )
    assert cm.complexity_of(ast.parse(source)) == 4


def test_halstead_volume_positive():
    assert cm.halstead_volume("x = 1 + 2\n") > 0
    assert cm.halstead_volume("") == 0


def test_inheritance_depth():
    source = (
        "class A: pass\n"
        "class B(A): pass\n"
        "class C(B): pass\n"
    )
    tree = ast.parse(source)
    bases = cm.inheritance_map(tree)
    assert cm.inheritance_depth("A", bases) == 1
    assert cm.inheritance_depth("B", bases) == 2
    assert cm.inheritance_depth("C", bases) == 3


def test_class_coupling():
    source = (
        "class A: pass\n"
        "class B:\n"
        "    def method(self, value: A):\n"
        "        return A()\n"
    )
    tree = ast.parse(source)
    classes = {node.name: node for node in ast.walk(tree)
               if isinstance(node, ast.ClassDef)}
    assert cm.class_coupling(classes["B"]) >= 1


def test_analyze_module(tmp_path):
    path = tmp_path / "sample.py"
    path.write_text(
        "class A:\n    pass\n\n"
        "def f(x):\n    if x:\n        return 1\n    return 0\n",
        encoding="utf-8",
    )
    module = cm.analyze_module(path, "sample")
    assert module["sloc"] == 7
    assert module["cc"] == 2
    assert module["mi"] > 0
    assert len(module["functions"]) == 1
    assert len(module["classes"]) == 1


def test_load_config(tmp_path):
    path = tmp_path / "config.txt"
    path.write_text("CA1502: 8  # test\nCA1505: 25\n", encoding="utf-8")
    config = cm.load_config(path)
    assert config["CA1502"] == 8
    assert config["CA1505"] == 25


def test_find_violations():
    modules = [{
        "name": "m",
        "mi": 5,
        "functions": [{"name": "f", "cc": 12}],
        "classes": [{"name": "A", "dit": 4, "coupling": 30}],
    }]
    violations = cm.find_violations(modules, cm.DEFAULT_CONFIG)
    rules = {item["rule"] for item in violations}
    assert rules == {"CA1501", "CA1502", "CA1505", "CA1506"}


def test_end_to_end(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "sample.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    out = tmp_path / "out"
    code = cm.main([
        str(source), "--root", str(tmp_path), "--out-dir", str(out),
        "--label", "test",
    ])
    assert code == 0
    payload = json.loads((out / "code-metrics-test.json").read_text())
    assert payload["summary"]["modules"] == 1
    assert (out / "code-metrics-test.xml").exists()
    assert (out / "code-metrics-test.csv").exists()
    assert (out / "code-metrics-test.md").exists()
