from sqlalchemy.orm import Session, joinedload
from app.models.models import Cart, CartItem, Product, User
from app.schemas.carts import CartUpdate, CartCreate
from app.utils.responses import ResponseHandler
from fastapi import HTTPException


class CartService:
    @staticmethod
    def get_all_carts(user: User, db: Session, page: int, limit: int):
        carts = (
            db.query(Cart)
            .options(joinedload(Cart.cart_items).joinedload(CartItem.product))
            .filter(Cart.user_id == user.id)
            .order_by(Cart.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return ResponseHandler.success(f"Page {page} with {limit} carts", carts)

    @staticmethod
    def get_cart(user: User, db: Session, cart_id: int):
        cart = (
            db.query(Cart)
            .options(joinedload(Cart.cart_items).joinedload(CartItem.product))
            .filter(Cart.id == cart_id, Cart.user_id == user.id)
            .first()
        )
        if not cart:
            ResponseHandler.not_found_error("Cart", cart_id)
        return ResponseHandler.get_single_success("cart", cart_id, cart)

    @staticmethod
    def _build_items(db: Session, cart_items):
        result = []
        total = 0
        for item in cart_items:
            product = db.query(Product).filter(Product.id == item.product_id, Product.is_published.is_(True)).first()
            if not product:
                ResponseHandler.not_found_error("Product", item.product_id)
            if item.quantity < 1:
                raise HTTPException(status_code=422, detail="Quantity must be at least 1")
            if item.quantity > product.stock:
                raise HTTPException(status_code=409, detail=f"Only {product.stock} units of {product.title} are available")
            subtotal = item.quantity * product.price * (1 - product.discount_percentage / 100)
            result.append((product, item.quantity, subtotal))
            total += subtotal
        return result, total

    @staticmethod
    def create_cart(user: User, db: Session, cart: CartCreate):
        if user.role not in ("buyer", "seller"):
            raise HTTPException(status_code=403, detail="This account cannot use a shopping cart")
        items, total = CartService._build_items(db, cart.cart_items)
        cart_db = Cart(user_id=user.id, total_amount=total)
        db.add(cart_db)
        db.flush()
        for product, quantity, subtotal in items:
            db.add(CartItem(cart_id=cart_db.id, product_id=product.id, quantity=quantity, subtotal=subtotal))
        db.commit()
        db.refresh(cart_db)
        return ResponseHandler.create_success("Cart", cart_db.id, cart_db)

    @staticmethod
    def update_cart(user: User, db: Session, cart_id: int, updated_cart: CartUpdate):
        cart = db.query(Cart).filter(Cart.id == cart_id, Cart.user_id == user.id).first()
        if not cart:
            ResponseHandler.not_found_error("Cart", cart_id)
        items, total = CartService._build_items(db, updated_cart.cart_items)
        db.query(CartItem).filter(CartItem.cart_id == cart_id).delete(synchronize_session=False)
        for product, quantity, subtotal in items:
            db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=quantity, subtotal=subtotal))
        cart.total_amount = total
        db.commit()
        db.refresh(cart)
        return ResponseHandler.update_success("cart", cart.id, cart)

    @staticmethod
    def delete_cart(user: User, db: Session, cart_id: int):
        cart = db.query(Cart).filter(Cart.id == cart_id, Cart.user_id == user.id).first()
        if not cart:
            ResponseHandler.not_found_error("Cart", cart_id)
        db.delete(cart)
        db.commit()
        return ResponseHandler.delete_success("Cart", cart_id, cart)
