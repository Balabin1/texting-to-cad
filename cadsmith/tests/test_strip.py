"""Code-fence stripping — pure Python, runs without cadquery/OCCT."""

from __future__ import annotations

from cadsmith.executor import strip_code_fences


def test_strip_plain_code():
    assert strip_code_fences("result = 1") == "result = 1"


def test_strip_fenced_python():
    text = "Here you go:\n```python\nresult = cq.Workplane('XY').box(1,1,1)\n```\n"
    assert strip_code_fences(text) == "result = cq.Workplane('XY').box(1,1,1)"


def test_strip_bare_fences():
    assert strip_code_fences("```\nx = 1\n```") == "x = 1"


def test_strip_keeps_internal_blank_lines():
    text = "```python\na = 1\n\nb = 2\n```"
    assert strip_code_fences(text) == "a = 1\n\nb = 2"
