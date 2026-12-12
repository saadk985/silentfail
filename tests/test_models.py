import json
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from silentfail.models import SCHEMAS, Case, Intent

CASE = Path("cases/bulk_rnaseq/SF-RNA-001")


@pytest.mark.parametrize("name, model", SCHEMAS.items())
def test_schema_matches_model(name, model):
    schema = Path(f"schemas/{name}-v1.schema.json")
    assert json.loads(schema.read_bytes()) == model.model_json_schema()


def test_case_metadata():
    case = Case.model_validate(yaml.safe_load((CASE / "case.yaml").read_bytes()))
    categories = yaml.safe_load(Path("taxonomy/categories.yaml").read_bytes())
    assert len(categories) == 12
    assert set(case.categories) <= categories.keys()
    assert case.rule_id == case.id == CASE.name
    assert case.pre_registered_criterion.min_concordance == 0.9


def test_legitimate_alternative():
    a, b = [Intent.model_validate(yaml.safe_load((CASE / f).read_bytes())).research_question.comparison
            for f in ("intent.yaml", "intent_reversed.yaml")]
    assert a.numerator == b.denominator == "treatment"
    assert a.denominator == b.numerator == "control"


@pytest.mark.parametrize("value", ["", "  ", "control", 2, None])
def test_validate_intent(value):
    data = yaml.safe_load((CASE / "intent.yaml").read_bytes())
    data["research_question"]["comparison"]["numerator"] = value
    with pytest.raises(ValidationError):
        Intent.model_validate(data)
