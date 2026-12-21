from typing import Literal, Optional
from urllib.parse import urlparse
from pydantic import BaseModel as PydanticBase, EmailStr, Field

try:
    from pydantic import ConfigDict, field_validator, model_validator
    PYDANTIC_V2 = True
except ImportError:  # Compatibilidad con Pydantic 1.x
    from pydantic import root_validator, validator
    PYDANTIC_V2 = False


def _strip_text_values(values):
    if isinstance(values, dict):
        return {
            key: (value.strip() if isinstance(value, str) and key != 'password' else value)
            for key, value in values.items()
        }
    return values


def _validate_image_url(v: Optional[str]) -> Optional[str]:
    if not v:
        return None
    u = urlparse(v)
    if u.scheme == 'https' and u.hostname and not u.username and not u.password:
        return v
    if v.startswith('/assets/products/') and '..' not in v and '\\' not in v:
        return v
    raise ValueError('Usa una imagen HTTPS o /assets/products/archivo.')


class BaseModel(PydanticBase):
    """Modelo base compatible con Pydantic 2.x (sin warnings) y fallback a 1.x."""

    if PYDANTIC_V2:
        model_config = ConfigDict(allow_inf_nan=False, extra='forbid')

        @model_validator(mode='before')
        @classmethod
        def strip_text(cls, values):
            return _strip_text_values(values)
    else:
        @root_validator(pre=True)
        def strip_text(cls, values):
            return _strip_text_values(values)

        class Config:
            allow_inf_nan = False
            extra = 'forbid'


class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(1, ge=1, le=50)


class CartQtyIn(BaseModel):
    quantity: int = Field(..., ge=1, le=50)


class NewsletterIn(BaseModel):
    email: EmailStr


class MatchIn(BaseModel):
    light: Literal['low', 'medium', 'high']
    pets: Literal['yes', 'no']
    experience: Literal['new', 'mid']


class OrderIn(BaseModel):
    cart_id: str
    customer_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    shipping_address: str = Field(min_length=5, max_length=500)
    district: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=6, max_length=50)
    payment_method: str


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProductAdminIn(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=1, max_length=5000)
    category_id: int
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    image_url: Optional[str] = Field(default=None, max_length=1000)

    if PYDANTIC_V2:
        @field_validator('image_url')
        @classmethod
        def valid_image(cls, v):
            return _validate_image_url(v)
    else:
        @validator('image_url')
        def valid_image(cls, v):
            return _validate_image_url(v)

    art_key: str = 'plant'
    material: Optional[str] = None
    color: Optional[str] = None
    dimensions: Optional[str] = None
    taxable: bool = True
    tax_rate: float = Field(default=0.07, ge=0, le=1)
    tax_category: str = 'general_7'


class ProfileUpdateIn(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=50)
    default_address: Optional[str] = Field(default=None, max_length=500)
    default_district: Optional[str] = Field(default=None, max_length=120)


class OrderStatusIn(BaseModel):
    status: str = Field(min_length=3, max_length=40)
