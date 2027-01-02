"""RM792. Every stored double that permits zero stores just one zero."""

from math import copysign
from typing import get_args, get_origin

import pytest
from just_dna_format.base import AuthoredModel
from just_dna_format.reference import _ALL_MODELS, _FACT_MODELS
from pydantic import BaseModel, ValidationError
from pydantic_core import SchemaValidator, core_schema


def _contains_float(annotation: object) -> bool:
    return annotation is float or any(_contains_float(arg) for arg in get_args(annotation))


def _loads_positive_zero(model: type[BaseModel], name: str) -> bool:
    # Run the model's actual field pipeline, inherited validators included, without
    # fabricating the rest of a valid row. Keep the name for ValidationInfo.field_name.
    schema = model.__pydantic_core_schema__
    while schema["type"] != "model-fields":
        schema = schema["schema"]
    validator = SchemaValidator(core_schema.model_fields_schema({name: schema["fields"][name]}))
    annotation = model.model_fields[name].annotation
    vector = any(get_origin(t) is list for t in (annotation, *get_args(annotation)))

    def load(cell: str) -> float:
        value = validator.validate_python({name: [cell] if vector else cell})[0][name]
        return value[0] if vector else value

    try:
        load("0.0")
    except ValidationError as error:
        # A strictly positive quantity must still reject both signs.
        assert error.errors()[0]["type"] == "greater_than"
        with pytest.raises(ValidationError, match="greater_than"):
            load("-0.0")
        return True
    value = load("-0.0")
    return value == 0.0 and copysign(1, value) == 1


def test_every_stored_float_folds_negative_zero() -> None:
    fields = {
        (model, name)
        for model in _ALL_MODELS.values()
        if issubclass(model, AuthoredModel) or model in _FACT_MODELS.values()
        for name in model.model_fields
        if _contains_float(model.model_fields[name].annotation)
    }
    assert fields
    assert {(m.__name__, n) for m, n in fields if _loads_positive_zero(m, n)} == {
        (m.__name__, n) for m, n in fields
    }
