from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import declarative_base, sessionmaker
from typing import Generator
from app.core.config import settings

DATABASE_URL = f"postgresql://{settings.db_username}:{settings.db_password}@{settings.db_hostname}:{settings.db_port}/{settings.db_name}"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Base = declarative_base()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema():
    """Small idempotent upgrade for this project so existing local DBs keep working."""
    with engine.begin() as conn:
        enum_exists = conn.execute(text("SELECT 1 FROM pg_type WHERE typname='user_roles'")).scalar()
        if enum_exists:
            labels = [r[0] for r in conn.execute(text("SELECT e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid WHERE t.typname='user_roles' ORDER BY e.enumsortorder"))]
            if "user" in labels and "buyer" not in labels:
                conn.execute(text("ALTER TYPE user_roles RENAME VALUE 'user' TO 'buyer'"))
            elif "user" in labels and "buyer" in labels:
                conn.execute(text("UPDATE users SET role='buyer' WHERE role='user'"))
            conn.execute(text("ALTER TYPE user_roles ADD VALUE IF NOT EXISTS 'buyer'"))
            conn.execute(text("ALTER TYPE user_roles ADD VALUE IF NOT EXISTS 'seller'"))

        # Legacy Product table upgrade.
        tables = inspect(conn).get_table_names()
        if "products" in tables:
            columns = {c["name"] for c in inspect(conn).get_columns("products")}
            if "seller_id" not in columns:
                conn.execute(text("ALTER TABLE products ADD COLUMN seller_id INTEGER NULL"))
            fk_exists = conn.execute(text("SELECT 1 FROM pg_constraint WHERE conname='fk_products_seller_id_users'" )).scalar()
            if not fk_exists:
                conn.execute(text("ALTER TABLE products ADD CONSTRAINT fk_products_seller_id_users FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE SET NULL"))
            # If a legacy database already has products, attach them to the first
            # seller account when one exists so old listings remain orderable.
            conn.execute(text("UPDATE products SET seller_id=(SELECT id FROM users WHERE role='seller' ORDER BY id LIMIT 1) WHERE seller_id IS NULL AND EXISTS (SELECT 1 FROM users WHERE role='seller')"))
