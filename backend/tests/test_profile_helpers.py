import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.routers.profile_answer_helpers import (
    answer_is_visible,
    conditions_match,
    normalize_profile_answer,
)
from app.routers.profile_mapping_helpers import (
    mapped_profile_answer_value,
    resolve_profile_mapping_rows,
)


@pytest.mark.parametrize("question_type,value,choices,expected", [
    ("text", "  Hello  ", None, "Hello"),
    ("text", "   ", None, None),
    ("text", None, None, None),
    ("checkbox", False, None, "false"),
    ("checkbox", "no", None, "false"),
    ("checkbox", "yes", None, "true"),
    ("date", "2026-11-05", None, "2026-11-05"),
    ("select", "B", ["A", "B"], "B"),
    ("multiselect", ["B", "A"], ["A", "B", "C"], '["A","B"]'),
    ("multiselect", [], ["A", "B"], None),
])
def test_answer_normalization(question_type, value, choices, expected):
    assert normalize_profile_answer(question_type, value, choices) == expected


@pytest.mark.parametrize("question_type,value,choices", [
    ("date", "11/05/2026", None),
    ("date", 12, None),
    ("select", "C", ["A", "B"]),
    ("multiselect", "A", ["A"]),
    ("multiselect", ["A", "A"], ["A"]),
    ("multiselect", ["C"], ["A", "B"]),
    ("multiselect", [1], ["A", "B"]),
])
def test_invalid_answers_return_422(question_type, value, choices):
    with pytest.raises(HTTPException) as error:
        normalize_profile_answer(question_type, value, choices)
    assert error.value.status_code == 422


def test_condition_matching_supports_multi_select_and_missing_answers():
    assert conditions_match(None, {}) is True
    assert conditions_match({"role": "board"}, {"role": "board"}) is True
    assert conditions_match({"role": "board"}, {"role": '["board","other"]'}) is True
    assert conditions_match({"role": "board"}, {"role": "staff"}) is False
    assert conditions_match({"missing": "value"}, {}) is False
    assert answer_is_visible(SimpleNamespace(show_when={"role": "board"}), {"role": "board"}) is True


def test_mapping_selects_single_visible_applicable_source():
    field_a = SimpleNamespace(field_name="org", applies_when={"kind": "A"})
    field_b = SimpleNamespace(field_name="org", applies_when={"kind": "B"})
    question_a = SimpleNamespace(id="a", show_when=None)
    question_b = SimpleNamespace(id="b", show_when=None)
    rows = [(field_a, question_a, object()), (field_b, question_b, object())]
    assert resolve_profile_mapping_rows(rows, {"kind": "A"}) == [rows[0]]
    assert resolve_profile_mapping_rows(rows, {"kind": "B"}) == [rows[1]]
    assert resolve_profile_mapping_rows(rows, {"kind": "other"}) == []


def test_mapping_rejects_ambiguous_sources():
    rows = [
        (SimpleNamespace(field_name="org", applies_when=None), SimpleNamespace(id="a", show_when=None), object()),
        (SimpleNamespace(field_name="org", applies_when=None), SimpleNamespace(id="b", show_when=None), object()),
    ]
    with pytest.raises(HTTPException) as error:
        resolve_profile_mapping_rows(rows, {})
    assert error.value.status_code == 409
    assert "multiple applicable sources" in error.value.detail


def test_mapping_template_only_uses_visible_present_answers():
    field = SimpleNamespace(answer_template="{first} {last}", value_map=None)
    questions = {
        "first": SimpleNamespace(show_when=None),
        "last": SimpleNamespace(show_when=None),
    }
    assert mapped_profile_answer_value(field, None, {"first": "North", "last": "Star"}, questions) == "North Star"
    assert mapped_profile_answer_value(field, None, {"first": "North", "last": None}, questions) is None
    field.answer_template = "{first!r}"
    assert mapped_profile_answer_value(field, None, {"first": "North"}, questions) is None


def test_mapping_value_map_and_fallback():
    field = SimpleNamespace(answer_template=None, value_map={"yes": "Yes"})
    assert mapped_profile_answer_value(field, "yes", {}, {}) == "Yes"
    assert mapped_profile_answer_value(field, "missing", {}, {}) is None
    field.value_map = ["not", "a", "dict"]
    assert mapped_profile_answer_value(field, "yes", {}, {}) is None
    field.value_map = None
    assert mapped_profile_answer_value(field, "raw", {}, {}) == "raw"
