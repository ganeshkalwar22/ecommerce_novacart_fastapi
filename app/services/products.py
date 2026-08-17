from sqlalchemy.orm import Session
from app.models.models import Product, Category, User
from app.schemas.products import ProductCreate, ProductUpdate
from app.utils.responses import ResponseHandler


class ProductService:
    @staticmethod
    def get_all_products(db: Session, page: int, limit: int, search: str = ""):
        query = db.query(Product).filter(Product.is_published.is_(True))
        if search:
            query = query.filter(Product.title.ilike(f"%{search}%"))
        products = query.order_by(Product.id.desc()).limit(limit).offset((page - 1) * limit).all()
        return {"message": f"Page {page} with {limit} products", "data": products}

    @staticmethod
    def get_product(db: Session, product_id: int):
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            ResponseHandler.not_found_error("Product", product_id)
        return ResponseHandler.get_single_success(product.title, product_id, product)

    @staticmethod
    def create_product(db: Session, product: ProductCreate, seller: User):
        category = db.query(Category).filter(Category.id == product.category_id).first()
        if not category:
            ResponseHandler.not_found_error("Category", product.category_id)
        data = product.model_dump()
        db_product = Product(**data, seller_id=seller.id)
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        return ResponseHandler.create_success(db_product.title, db_product.id, db_product)

    @staticmethod
    def update_product(db: Session, product_id: int, updated_product: ProductUpdate, seller: User):
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            ResponseHandler.not_found_error("Product", product_id)
        if seller.role != "admin" and product.seller_id != seller.id:
            raise PermissionError("You can only edit your own products")
        data = updated_product.model_dump(exclude_unset=True)
        if "category_id" in data and not db.query(Category).filter(Category.id == data["category_id"]).first():
            ResponseHandler.not_found_error("Category", data["category_id"])
        for key, value in data.items():
            setattr(product, key, value)
        db.commit()
        db.refresh(product)
        return ResponseHandler.update_success(product.title, product.id, product)

    @staticmethod
    def delete_product(db: Session, product_id: int, seller: User):
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            ResponseHandler.not_found_error("Product", product_id)
        if seller.role != "admin" and product.seller_id != seller.id:
            raise PermissionError("You can only delete your own products")
        db.delete(product)
        db.commit()
        return ResponseHandler.delete_success(product.title, product.id, product)

    @staticmethod
    def get_seller_products(db: Session, seller: User):
        return {"message": "Your products", "data": db.query(Product).filter(Product.seller_id == seller.id).order_by(Product.id.desc()).all()}
