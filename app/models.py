from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import String,Integer,Text,Boolean,DateTime,ForeignKey,Numeric,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column,relationship
from .db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Category(Base):
    __tablename__='categories'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String(100),unique=True,index=True)
    slug:Mapped[str]=mapped_column(String(80),unique=True,index=True)
    icon_key:Mapped[str]=mapped_column(String(30),default='plant')
    is_active:Mapped[bool]=mapped_column(Boolean,default=True)
    products:Mapped[list['Product']]=relationship(back_populates='category')

class Product(Base):
    __tablename__='products'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    sku:Mapped[str]=mapped_column(String(50),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(160),index=True)
    slug:Mapped[str]=mapped_column(String(160),unique=True,index=True)
    description:Mapped[str]=mapped_column(Text)
    price:Mapped[Decimal]=mapped_column(Numeric(10,2))
    stock:Mapped[int]=mapped_column(Integer,default=0)
    image_url:Mapped[str|None]=mapped_column(String(1000),nullable=True)
    art_key:Mapped[str]=mapped_column(String(40),default='plant')
    material:Mapped[str|None]=mapped_column(String(120),nullable=True)
    color:Mapped[str|None]=mapped_column(String(100),nullable=True)
    dimensions:Mapped[str|None]=mapped_column(String(120),nullable=True)
    care_level:Mapped[str|None]=mapped_column(String(80),nullable=True)
    light_requirement:Mapped[str|None]=mapped_column(String(100),nullable=True)
    pet_safe:Mapped[bool|None]=mapped_column(Boolean,nullable=True)
    taxable:Mapped[bool]=mapped_column(Boolean,default=True)
    tax_rate:Mapped[Decimal]=mapped_column(Numeric(5,4),default=Decimal('0.07'))
    tax_category:Mapped[str]=mapped_column(String(40),default='general_7')
    is_active:Mapped[bool]=mapped_column(Boolean,default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    category_id:Mapped[int]=mapped_column(ForeignKey('categories.id'))
    category:Mapped['Category']=relationship(back_populates='products')

class Cart(Base):
    __tablename__='carts'
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    status:Mapped[str]=mapped_column(String(20),default='active')
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    items:Mapped[list['CartItem']]=relationship(back_populates='cart',cascade='all, delete-orphan')
class CartItem(Base):
    __tablename__='cart_items'; __table_args__=(UniqueConstraint('cart_id','product_id',name='uq_cart_product'),)
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    cart_id:Mapped[str]=mapped_column(ForeignKey('carts.id'))
    product_id:Mapped[int]=mapped_column(ForeignKey('products.id'))
    quantity:Mapped[int]=mapped_column(Integer,default=1)
    cart:Mapped['Cart']=relationship(back_populates='items')
    product:Mapped['Product']=relationship()

class NewsletterSubscriber(Base):
    __tablename__='newsletter_subscribers'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)

class User(Base):
    __tablename__='users'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
    email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
    phone:Mapped[str|None]=mapped_column(String(50),nullable=True)
    default_address:Mapped[str|None]=mapped_column(Text,nullable=True)
    default_district:Mapped[str|None]=mapped_column(String(120),nullable=True)
    password_hash:Mapped[str]=mapped_column(String(255))
    role:Mapped[str]=mapped_column(String(20),default='customer')
    is_active:Mapped[bool]=mapped_column(Boolean,default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    sessions:Mapped[list['UserSession']]=relationship(back_populates='user',cascade='all, delete-orphan')
    orders:Mapped[list['Order']]=relationship(back_populates='user')
    favorites:Mapped[list['Favorite']]=relationship(back_populates='user',cascade='all, delete-orphan')


class Favorite(Base):
    __tablename__='favorites'
    __table_args__=(UniqueConstraint('user_id','product_id',name='uq_user_favorite_product'),)
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    product_id:Mapped[int]=mapped_column(ForeignKey('products.id'),index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    user:Mapped['User']=relationship(back_populates='favorites')
    product:Mapped['Product']=relationship()

class UserSession(Base):
    __tablename__='user_sessions'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    token_hash:Mapped[str]=mapped_column(String(64),unique=True,index=True)
    expires_at:Mapped[datetime]=mapped_column(DateTime,index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    user:Mapped['User']=relationship(back_populates='sessions')

class Order(Base):
    __tablename__='orders'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    order_number:Mapped[str]=mapped_column(String(30),unique=True,index=True)
    user_id:Mapped[int|None]=mapped_column(ForeignKey('users.id'),nullable=True)
    guest_token_hash:Mapped[str|None]=mapped_column(String(64),nullable=True)
    customer_name:Mapped[str]=mapped_column(String(160))
    email:Mapped[str]=mapped_column(String(255))
    phone:Mapped[str]=mapped_column(String(50))
    shipping_address:Mapped[str]=mapped_column(Text)
    district:Mapped[str]=mapped_column(String(120))
    payment_method:Mapped[str]=mapped_column(String(50))
    status:Mapped[str]=mapped_column(String(40),default='confirmed')
    subtotal:Mapped[Decimal]=mapped_column(Numeric(10,2),default=Decimal('0.00'))
    tax_total:Mapped[Decimal]=mapped_column(Numeric(10,2),default=Decimal('0.00'))
    total:Mapped[Decimal]=mapped_column(Numeric(10,2))
    created_at:Mapped[datetime]=mapped_column(DateTime,default=utc_now)
    items:Mapped[list['OrderItem']]=relationship(back_populates='order',cascade='all, delete-orphan')
    user:Mapped['User|None']=relationship(back_populates='orders')
class OrderItem(Base):
    __tablename__='order_items'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    order_id:Mapped[int]=mapped_column(ForeignKey('orders.id'))
    product_id:Mapped[int]=mapped_column(Integer)
    sku:Mapped[str]=mapped_column(String(50))
    name:Mapped[str]=mapped_column(String(160))
    unit_price:Mapped[Decimal]=mapped_column(Numeric(10,2))
    quantity:Mapped[int]=mapped_column(Integer)
    subtotal:Mapped[Decimal]=mapped_column(Numeric(10,2))
    tax_rate:Mapped[Decimal]=mapped_column(Numeric(5,4),default=Decimal('0.00'))
    tax_amount:Mapped[Decimal]=mapped_column(Numeric(10,2),default=Decimal('0.00'))
    order:Mapped['Order']=relationship(back_populates='items')
