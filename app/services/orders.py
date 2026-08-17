from collections import defaultdict
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, BackgroundTasks
from app.models.models import Cart, CartItem, Order, OrderItem, Product, User
from app.services.email import send_email, seller_order_email


class OrderService:
    @staticmethod
    def place_order(user: User, cart_id: int, db: Session, background_tasks: BackgroundTasks):
        if user.role != "buyer":
            raise HTTPException(status_code=403, detail="Only buyers can place orders")

        cart = (
            db.query(Cart)
            .options(joinedload(Cart.cart_items).joinedload(CartItem.product).joinedload(Product.seller))
            .filter(Cart.id == cart_id, Cart.user_id == user.id)
            .first()
        )
        if not cart or not cart.cart_items:
            raise HTTPException(status_code=404, detail="Saved cart is empty or not found")

        order = Order(buyer_id=user.id, status="pending", total_amount=0)
        db.add(order)
        db.flush()

        seller_items = defaultdict(list)
        total = 0.0
        for item in cart.cart_items:
            product = item.product
            if not product or not product.is_published:
                raise HTTPException(status_code=409, detail=f"Product #{item.product_id} is no longer available")
            if item.quantity > product.stock:
                raise HTTPException(status_code=409, detail=f"Only {product.stock} units of {product.title} are available")
            if not product.seller_id:
                raise HTTPException(status_code=409, detail=f"{product.title} has no seller assigned")

            price = float(product.price) * (1 - float(product.discount_percentage or 0) / 100)
            subtotal = price * item.quantity
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                seller_id=product.seller_id,
                product_title=product.title,
                quantity=item.quantity,
                price=price,
                subtotal=subtotal,
            )
            db.add(order_item)
            seller_items[product.seller_id].append(order_item)
            total += subtotal

        order.total_amount = total
        db.query(CartItem).filter(CartItem.cart_id == cart.id).delete(synchronize_session=False)
        db.delete(cart)
        db.commit()
        db.refresh(order)

        for seller_id, items in seller_items.items():
            seller = db.query(User).filter(User.id == seller_id).first()
            if seller and seller.email:
                subject, body, html = seller_order_email(seller, user, order, items)
                background_tasks.add_task(send_email, seller.email, subject, body, html)

        # Buyer confirmation is a useful extra so the customer has a receipt-like email.
        subject = f"NovaCart — Order #{order.id} received"
        body = f"Hi {user.full_name},\n\nYour NovaCart order #{order.id} has been placed successfully.\nTotal: ₹{order.total_amount:,.2f}\nStatus: Pending\n\nSeller(s) have been notified.\n\nNovaCart Team"
        html = f"<div style='font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:32px'><h1>Order #{order.id} received</h1><p>Hi <strong>{user.full_name}</strong>,</p><p>Your order has been placed successfully.</p><p><strong>Total:</strong> ₹{order.total_amount:,.2f}<br><strong>Status:</strong> Pending</p><p>The relevant seller(s) have been notified.</p><p>— NovaCart Team</p></div>"
        background_tasks.add_task(send_email, user.email, subject, body, html)
        return order

    @staticmethod
    def get_buyer_orders(user: User, db: Session):
        if user.role != "buyer":
            raise HTTPException(status_code=403, detail="Buyer role required")
        orders = db.query(Order).options(joinedload(Order.items)).filter(Order.buyer_id == user.id).order_by(Order.id.desc()).all()
        return {"message": "Your orders", "data": orders}

    @staticmethod
    def get_seller_orders(user: User, db: Session):
        if user.role not in ("seller", "admin"):
            raise HTTPException(status_code=403, detail="Seller role required")
        orders = (
            db.query(Order)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .options(joinedload(Order.items), joinedload(Order.buyer))
            .filter(OrderItem.seller_id == user.id)
            .distinct()
            .order_by(Order.id.desc())
            .all()
        )
        return {"message": "Seller orders", "data": orders}

    @staticmethod
    def update_status(user: User, order_id: int, new_status: str, db: Session):
        allowed = {"pending", "accepted", "rejected", "completed", "cancelled"}
        if new_status not in allowed:
            raise HTTPException(status_code=422, detail=f"Status must be one of: {', '.join(sorted(allowed))}")
        order = db.query(Order).options(joinedload(Order.items)).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        if user.role == "seller":
            if not any(i.seller_id == user.id for i in order.items):
                raise HTTPException(status_code=403, detail="You can only update orders containing your products")
        elif user.role != "admin":
            raise HTTPException(status_code=403, detail="Seller role required")
        order.status = new_status
        db.commit()
        db.refresh(order)
        return order
