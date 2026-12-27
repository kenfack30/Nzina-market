import json
import sqlite3

class ProductService:
    @staticmethod
    def _get_category_id(db, category_name):
        """Look up category_id from category name. Returns None if category_name is None/empty."""
        if not category_name:
            return None
        cursor = db.cursor()
        cursor.execute("SELECT id FROM categories WHERE name = ?", (category_name,))
        row = cursor.fetchone()
        return row['id'] if row else None

    @staticmethod
    def create_physical(db, seller_id, category_id, title, description, price, stock, weight, dimensions, shipping_city, photos):
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO products_physical (seller_id, category_id, title, description, price, stock, weight, dimensions, shipping_city, photos) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (seller_id, category_id, title, description, price, stock, weight, dimensions, shipping_city, json.dumps(photos))
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def create_digital(db, seller_id, category_id, title, description, price, file_path, file_size, cover_image=None):
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO products_digital (seller_id, category_id, title, description, price, file_path, file_size, cover_image) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (seller_id, category_id, title, description, price, file_path, file_size, cover_image)
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def _build_physical_query(db, search=None, category=None, city=None, min_price=None, max_price=None):
        """Build the WHERE clause for physical products, handling category as name or ID."""
        query = """
            SELECT p.*, u.is_verified_seller, u.average_rating as seller_rating, u.full_name as seller_name
            FROM products_physical p
            JOIN users u ON p.seller_id = u.id
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND (p.title LIKE ? OR p.description LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        if category:
            # Try as name first, then as ID
            cat_id = ProductService._get_category_id(db, category)
            if cat_id is not None:
                query += " AND p.category_id = ?"
                params.append(cat_id)
            else:
                # Category not found - return empty (no 422)
                query += " AND p.id = -1"  # impossible condition
        if city:
            query += " AND p.shipping_city = ?"
            params.append(city)
        if min_price is not None:
            query += " AND p.price >= ?"
            params.append(min_price)
        if max_price is not None:
            query += " AND p.price <= ?"
            params.append(max_price)

        # Priority to verified sellers
        query += " ORDER BY u.is_verified_seller DESC, p.created_at DESC"

        return query, params

    @staticmethod
    def get_physical_products(db, search=None, category=None, city=None, min_price=None, max_price=None):
        query, params = ProductService._build_physical_query(db, search, category, city, min_price, max_price)
        cursor = db.cursor()
        cursor.execute(query, params)
        results = [dict(r) for r in cursor.fetchall()]
        # Return empty array instead of 422
        return results

    @staticmethod
    def _build_digital_query(db, search=None, category=None, min_price=None, max_price=None):
        """Build the WHERE clause for digital products."""
        query = """
            SELECT p.*, u.is_verified_seller, u.average_rating as seller_rating, u.full_name as seller_name
            FROM products_digital p
            JOIN users u ON p.seller_id = u.id
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND (p.title LIKE ? OR p.description LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        if category:
            cat_id = ProductService._get_category_id(db, category)
            if cat_id is not None:
                query += " AND p.category_id = ?"
                params.append(cat_id)
            else:
                query += " AND p.id = -1"
        if min_price is not None:
            query += " AND p.price >= ?"
            params.append(min_price)
        if max_price is not None:
            query += " AND p.price <= ?"
            params.append(max_price)

        query += " ORDER BY u.is_verified_seller DESC, p.created_at DESC"

        return query, params

    @staticmethod
    def get_digital_products(db, search=None, category=None, min_price=None, max_price=None):
        query, params = ProductService._build_digital_query(db, search, category, min_price, max_price)
        cursor = db.cursor()
        cursor.execute(query, params)
        results = [dict(r) for r in cursor.fetchall()]
        return results
