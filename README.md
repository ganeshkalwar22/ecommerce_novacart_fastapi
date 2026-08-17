# NovaCart Marketplace

NovaCart is a FastAPI + PostgreSQL marketplace with two public account types:

- **Buyer** — browse products, save a cart, place orders and view order history.
- **Seller** — create products, edit/delete their own listings and manage orders containing their products.
- **Admin** — retained as an internal platform role for maintenance; it is **not offered during public signup and is not exposed in the storefront UI**.

## Main workflow

```text
Buyer signup
   ↓
Welcome/registration email
   ↓
Browse → Cart → Save cart → Place order
                              ↓
                    Seller email notification
                              ↓
                    Seller accepts/rejects order
```

## Email setup

Copy `.env.example` to `.env` and fill in your PostgreSQL and SMTP values.

For Gmail, create a Google App Password and put it in `SMTP_PASSWORD`. Never put your normal Gmail password in the project.

If SMTP values are empty, the app still runs; emails are logged as skipped instead of breaking registration or ordering.

## Run locally

```bash
python3.11 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env
python migrate.py
python run.py
```

Open:

```text
http://127.0.0.1:8000/
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

## Database upgrade

`migrate.py` is intentionally idempotent for this project. It:

1. upgrades the legacy `user` role to `buyer`;
2. adds the `seller` role;
3. adds `products.seller_id` to an existing database;
4. creates the order and order-item tables.

Run it once after replacing the old project, then start the server.

## Important security behavior

- Public signup accepts only `buyer` or `seller`.
- Product creation requires a seller (or internal admin).
- A seller can only edit/delete products where `product.seller_id == current_user.id`.
- Seller order listings only contain orders with that seller's products.
- The storefront does not expose the old Admin → Users dashboard.
- The backend still protects `/users/*` with the admin role for platform maintenance.

## Order emails

When a buyer places a saved cart as an order:

- the order is created in PostgreSQL;
- each involved seller receives a separate email containing only their products from that order;
- the buyer receives an order confirmation email;
- the buyer can see the order in **My Orders**;
- the seller can accept/reject it from **Seller Center → Orders**.
