"""
NovaCart database migration.

This migration is designed to upgrade an existing NovaCart PostgreSQL
database without deleting existing users, products, carts, or orders.

It safely:
    1. Adds the seller role to user_roles.
    2. Adds seller_id to products.
    3. Creates/updates orders.
    4. Creates/updates order_items.
    5. Adds product_title and subtotal to order_items.
    6. Creates any missing SQLAlchemy tables.

Run with:

    python3.11 migrate.py
"""

from sqlalchemy import create_engine, text

from app.core.config import settings
from app.db.database import Base, engine
from app.models import models  # noqa: F401


# ============================================================
# 1. ADD SELLER ROLE SAFELY
# ============================================================

def add_seller_role():
    """
    Add 'seller' to the PostgreSQL user_roles enum.

    PostgreSQL requires a newly added enum value to be committed
    before it can be used in another SQL statement.

    Therefore this operation uses AUTOCOMMIT.
    """

    enum_engine = create_engine(
        engine.url,
        isolation_level="AUTOCOMMIT",
    )

    try:
        with enum_engine.connect() as conn:

            result = conn.execute(
                text(
                    """
                    SELECT 1
                    FROM pg_enum
                    WHERE enumlabel = 'seller'
                    AND enumtypid = (
                        SELECT oid
                        FROM pg_type
                        WHERE typname = 'user_roles'
                    )
                    """
                )
            )

            if result.first() is None:
                print("Adding 'seller' role to user_roles...")

                conn.execute(
                    text(
                        """
                        ALTER TYPE user_roles
                        ADD VALUE 'seller'
                        """
                    )
                )

                print("'seller' role added successfully.")

            else:
                print("'seller' role already exists.")

    finally:
        enum_engine.dispose()


# ============================================================
# 2. ADD SELLER_ID TO PRODUCTS
# ============================================================

def update_products(conn):
    """
    Add seller_id to products if it doesn't already exist.
    """

    print("Checking products table...")

    conn.execute(
        text(
            """
            ALTER TABLE products
            ADD COLUMN IF NOT EXISTS seller_id INTEGER
            """
        )
    )

    # Check whether the foreign key already exists.
    constraint_exists = conn.execute(
        text(
            """
            SELECT 1
            FROM pg_constraint
            WHERE conname = 'products_seller_id_fkey'
            """
        )
    ).first()

    if constraint_exists is None:

        print("Adding products.seller_id foreign key...")

        conn.execute(
            text(
                """
                ALTER TABLE products
                ADD CONSTRAINT products_seller_id_fkey
                FOREIGN KEY (seller_id)
                REFERENCES users(id)
                ON DELETE SET NULL
                """
            )
        )

    else:
        print("products.seller_id foreign key already exists.")


# ============================================================
# 3. ASSIGN OLD PRODUCTS TO A SELLER
# ============================================================

def assign_old_products(conn):
    """
    Existing products created before seller support may have
    seller_id = NULL.

    If a seller already exists, assign those old products to
    the first seller.

    New products created by sellers will use the authenticated
    seller automatically and will not depend on this migration.
    """

    print("Checking existing products without sellers...")

    conn.execute(
        text(
            """
            UPDATE products
            SET seller_id = (
                SELECT id
                FROM users
                WHERE role = 'seller'
                ORDER BY id
                LIMIT 1
            )
            WHERE seller_id IS NULL
            AND EXISTS (
                SELECT 1
                FROM users
                WHERE role = 'seller'
            )
            """
        )
    )

    print("Existing products checked.")


# ============================================================
# 4. CREATE ORDERS TABLE
# ============================================================

def create_orders_table(conn):
    """
    Create the orders table if it doesn't exist.
    """

    print("Checking orders table...")

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS orders (

                id SERIAL PRIMARY KEY,

                buyer_id INTEGER NOT NULL,

                total_amount NUMERIC(12, 2)
                    NOT NULL DEFAULT 0,

                status VARCHAR(30)
                    NOT NULL DEFAULT 'pending',

                created_at TIMESTAMP
                    NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT orders_buyer_id_fkey
                FOREIGN KEY (buyer_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
            """
        )
    )

    print("Orders table ready.")


# ============================================================
# 5. CREATE ORDER_ITEMS TABLE
# ============================================================

def create_order_items_table(conn):
    """
    Create order_items with the complete schema expected by
    the current SQLAlchemy model.
    """

    print("Checking order_items table...")

    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS order_items (

                id SERIAL PRIMARY KEY,

                order_id INTEGER NOT NULL,

                product_id INTEGER NOT NULL,

                seller_id INTEGER NOT NULL,

                product_title VARCHAR(255),

                quantity INTEGER NOT NULL,

                price NUMERIC(12, 2) NOT NULL,

                subtotal NUMERIC(12, 2),

                CONSTRAINT order_items_order_id_fkey
                FOREIGN KEY (order_id)
                REFERENCES orders(id)
                ON DELETE CASCADE,

                CONSTRAINT order_items_product_id_fkey
                FOREIGN KEY (product_id)
                REFERENCES products(id)
                ON DELETE CASCADE,

                CONSTRAINT order_items_seller_id_fkey
                FOREIGN KEY (seller_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
            """
        )
    )

    print("order_items table ready.")


# ============================================================
# 6. UPGRADE EXISTING ORDER_ITEMS TABLE
# ============================================================

def update_order_items(conn):
    """
    Important:

    If order_items already existed from the old version of
    NovaCart, CREATE TABLE IF NOT EXISTS does NOT modify it.

    Therefore explicitly add the columns required by the new
    application.
    """

    print("Checking order_items columns...")

    # --------------------------------------------------------
    # product_title
    # --------------------------------------------------------

    conn.execute(
        text(
            """
            ALTER TABLE order_items
            ADD COLUMN IF NOT EXISTS product_title VARCHAR(255)
            """
        )
    )

    # --------------------------------------------------------
    # subtotal
    # --------------------------------------------------------

    conn.execute(
        text(
            """
            ALTER TABLE order_items
            ADD COLUMN IF NOT EXISTS subtotal NUMERIC(12, 2)
            """
        )
    )

    print("order_items columns updated.")


# ============================================================
# 7. FILL OLD ORDER_ITEM DATA
# ============================================================

def populate_old_order_items(conn):
    """
    For old order_items rows, populate product_title and
    subtotal where possible.

    This is safe because it only modifies rows where the new
    fields are NULL.
    """

    print("Updating existing order items...")

    # --------------------------------------------------------
    # Fill product_title from products
    # --------------------------------------------------------

    conn.execute(
        text(
            """
            UPDATE order_items oi
            SET product_title = p.title
            FROM products p
            WHERE oi.product_id = p.id
            AND oi.product_title IS NULL
            """
        )
    )

    # --------------------------------------------------------
    # Calculate subtotal
    # --------------------------------------------------------

    conn.execute(
        text(
            """
            UPDATE order_items
            SET subtotal = price * quantity
            WHERE subtotal IS NULL
            """
        )
    )

    print("Existing order items updated.")


# ============================================================
# 8. OPTIONAL: ENSURE ORDER STATUS COLUMN EXISTS
# ============================================================

def update_orders(conn):
    """
    Make sure older databases have all required order columns.
    """

    print("Checking orders columns...")

    conn.execute(
        text(
            """
            ALTER TABLE orders
            ADD COLUMN IF NOT EXISTS total_amount
            NUMERIC(12, 2) NOT NULL DEFAULT 0
            """
        )
    )

    conn.execute(
        text(
            """
            ALTER TABLE orders
            ADD COLUMN IF NOT EXISTS status
            VARCHAR(30) NOT NULL DEFAULT 'pending'
            """
        )
    )

    conn.execute(
        text(
            """
            ALTER TABLE orders
            ADD COLUMN IF NOT EXISTS created_at
            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            """
        )
    )

    print("Orders columns updated.")


# ============================================================
# 9. MAIN MIGRATION
# ============================================================

def migrate():

    print()
    print("=" * 60)
    print("Starting NovaCart database migration...")
    print("=" * 60)
    print()

    # --------------------------------------------------------
    # STEP 0
    # Ensure the current SQLAlchemy schema exists before applying
    # compatibility upgrades. This makes migrate.py usable on a
    # brand-new Docker PostgreSQL database as well as an older one.
    # --------------------------------------------------------
    print("Creating any missing base tables...")
    Base.metadata.create_all(bind=engine)

    # --------------------------------------------------------
    # STEP 1
    # Add seller enum first.
    #
    # This MUST happen outside the transaction used by the
    # remaining migration because PostgreSQL requires the new
    # enum value to be committed before it can be queried.
    # --------------------------------------------------------

    add_seller_role()

    # --------------------------------------------------------
    # STEP 2
    # Everything below runs in one normal transaction.
    # --------------------------------------------------------

    with engine.begin() as conn:

        print()
        print("Updating database schema...")
        print()

        # Password reset tokens
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash VARCHAR(64) UNIQUE NOT NULL,
                expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
                used_at TIMESTAMP WITH TIME ZONE NULL,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # Product reviews
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                comment VARCHAR(1000) NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT uq_reviews_product_buyer UNIQUE (product_id, buyer_id)
            )
        """))

        # Products
        update_products(conn)

        # Old products
        assign_old_products(conn)

        # Orders
        create_orders_table(conn)
        update_orders(conn)

        # Order items
        create_order_items_table(conn)
        update_order_items(conn)

        # Old order items
        populate_old_order_items(conn)

        print()
        print("Database changes committed successfully.")
        print()

    # --------------------------------------------------------
    # STEP 3
    # Create any SQLAlchemy tables that don't exist.
    # --------------------------------------------------------

    print("Checking SQLAlchemy tables...")

    Base.metadata.create_all(bind=engine)

    print("SQLAlchemy tables ready.")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        migrate()

        print()
        print("=" * 60)
        print("NovaCart database schema is up to date.")
        print("=" * 60)
        print()

    except Exception as e:

        print()
        print("=" * 60)
        print("DATABASE MIGRATION FAILED")
        print("=" * 60)
        print()
        print(str(e))
        print()

        raise