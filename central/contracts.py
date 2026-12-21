"""Contrato compartido por el puente y la API. Producto normalizado sin inferencias."""
from typing import Annotated, Dict, Literal, Optional
from pydantic import BaseModel

try:
    from pydantic import ConfigDict, StringConstraints, field_validator, model_validator
    PYDANTIC_V2 = True
except ImportError:  # Compatibilidad con Pydantic 1.x
    from pydantic import constr, root_validator, validator
    PYDANTIC_V2 = False


def _bounded_str(min_len: int, max_len: int):
    if PYDANTIC_V2:
        return Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=min_len, max_length=max_len)]
    return constr(strict=True, strip_whitespace=True, min_length=min_len, max_length=max_len)


def _validate_attributes(value: dict) -> dict:
    if not 1 <= len(value) <= 20:
        raise ValueError('Se requieren entre 1 y 20 atributos con valores textuales.')
    if sum(len(k) + len(v) for k, v in value.items()) > 8000:
        raise ValueError('Los atributos exceden 8000 caracteres.')
    return value


def _validate_assistance_inputs(context, product, model):
    if (context is None) == (product is None):
        raise ValueError('Envía exactamente uno: product o context.')
    if model in ('llama', 'gpt', 'flan-t5') and product is None:
        raise ValueError('Los modelos de la tesis (Llama, GPT y FLAN-T5) requieren product estructurado en esta etapa.')
    if model == 'local' and context is None:
        raise ValueError('El piloto Qwen conserva el contrato context.')


class StrictModel(BaseModel):
    if PYDANTIC_V2:
        model_config = ConfigDict(extra='forbid')
    else:
        class Config:
            extra = 'forbid'


ProductIdStr = _bounded_str(1, 100)
ProductNameStr = _bounded_str(1, 200)
AttrKeyStr = _bounded_str(1, 80)
AttrValStr = _bounded_str(1, 600)
ContextStr = _bounded_str(1, 10000)


class ProductIn(StrictModel):
    product_id: ProductIdStr
    name: ProductNameStr
    attributes: Dict[AttrKeyStr, AttrValStr]

    if PYDANTIC_V2:
        @field_validator('attributes')
        @classmethod
        def bounded(cls, value):
            return _validate_attributes(value)
    else:
        @validator('attributes')
        def bounded(cls, value):
            return _validate_attributes(value)


class AssistanceIn(StrictModel):
    model: Literal['local', 'gpt', 'flan-t5', 'llama']
    task: Literal['explain', 'summarize', 'describe', 'labels', 'navigation', 'forms']
    context: Optional[ContextStr] = None
    product: Optional[ProductIn] = None

    if PYDANTIC_V2:
        @model_validator(mode='after')
        def input_for_model(self):
            _validate_assistance_inputs(self.context, self.product, self.model)
            return self
    else:
        @root_validator(skip_on_failure=True)
        def input_for_model(cls, values):
            _validate_assistance_inputs(values.get('context'), values.get('product'), values.get('model'))
            return values
