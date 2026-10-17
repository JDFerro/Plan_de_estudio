"""
PROYECTO: Tienda Online — parte ORM (SQLAlchemy)
==================================================
Este script:
  1) Define los mismos 5 modelos que ya existen en 1_schema.sql,
     usando el estilo declarativo de SQLAlchemy 2.0.
  2) Reescribe 3 de las 10 consultas de 3_queries.sql usando el
     ORM en vez de SQL puro, para comparar ambos enfoques.

Cómo ejecutarlo:
  1) pip install sqlalchemy psycopg2-binary
  2) Ajusta la cadena de conexión DATABASE_URL más abajo si tu
     usuario/clave de Postgres son distintos.
  3) python 4_orm_sqlalchemy.py
"""

from sqlalchemy import (
    create_engine, ForeignKey, String, Numeric, Integer, TIMESTAMP, func
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship, Session
)

# ------------------------------------------------------------------
# Conexión — ajusta usuario/clave/host según tu instalación local
# ------------------------------------------------------------------
DATABASE_URL = "postgresql+psycopg2://postgres:0612Ferro@localhost:5432/tienda"
engine = create_engine(DATABASE_URL, echo=False)


class Base(DeclarativeBase):
    pass


# ------------------------------------------------------------------
# MODELOS — cada clase = una tabla. SQLAlchemy no crea las tablas
# aquí (ya existen, creadas por 1_schema.sql); solo las "mapea".
# ------------------------------------------------------------------
class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String, nullable=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    stock: Mapped[int] = mapped_column(Integer)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))

    category: Mapped["Category"] = relationship(back_populates="products")


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(150))
    created_at: Mapped[str] = mapped_column(TIMESTAMP)

    orders: Mapped[list["Order"]] = relationship(back_populates="customer")


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    order_date: Mapped[str] = mapped_column(TIMESTAMP)
    status: Mapped[str] = mapped_column(String(20))

    customer: Mapped["Customer"] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Numeric(10, 2))

    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()


# ------------------------------------------------------------------
# EQUIVALENTES ORM de 3 de las 10 consultas SQL originales
# ------------------------------------------------------------------
def query_1_productos_con_categoria(session: Session):
    """Equivale a la consulta 1 (INNER JOIN productos + categorías)."""
    rows = (
        session.query(Product.name, Product.price, Category.name)
        .join(Category, Product.category_id == Category.id)
        .order_by(Product.name)
        .all()
    )
    print("\n1) Productos con categoría (ORM):")
    for name, price, cat in rows:
        print(f"  {name:20s} ${price:>12,.2f}  {cat}")


def query_4_total_gastado_por_cliente(session: Session):
    """Equivale a la consulta 4 (JOIN + SUM + GROUP BY)."""
    rows = (
        session.query(
            Customer.name,
            func.sum(OrderItem.quantity * OrderItem.unit_price).label("total"),
        )
        .join(Order, Order.customer_id == Customer.id)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .filter(Order.status.in_(["paid", "shipped"]))
        .group_by(Customer.name)
        .order_by(func.sum(OrderItem.quantity * OrderItem.unit_price).desc())
        .all()
    )
    print("\n4) Total gastado por cliente (ORM):")
    for name, total in rows:
        print(f"  {name:20s} ${total:>12,.2f}")


def query_8_productos_sin_vender(session: Session):
    """Equivale a la consulta 8 (NOT EXISTS -> ~ Product.id.notin_())."""
    subq = session.query(OrderItem.product_id).distinct()
    rows = (
        session.query(Product.name)
        .filter(~Product.id.in_(subq))
        .all()
    )
    print("\n8) Productos que nunca se han vendido (ORM):")
    for (name,) in rows:
        print(f"  {name}")


if __name__ == "__main__":
    with Session(engine) as session:
        query_1_productos_con_categoria(session)
        query_4_total_gastado_por_cliente(session)
        query_8_productos_sin_vender(session)
