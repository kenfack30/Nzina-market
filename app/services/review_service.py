import sqlite3
from datetime import datetime, timedelta

class ReviewService:
    @staticmethod
    def add_review(db, order_id, reviewer_id, reviewee_id, rating, comment):
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO reviews (order_id, reviewer_id, reviewee_id, rating, comment) VALUES (?, ?, ?, ?, ?)",
            (order_id, reviewer_id, reviewee_id, rating, comment)
        )

        # Update reviewer's average rating (seller)
        cursor.execute("SELECT AVG(rating) as avg_rating FROM reviews WHERE reviewee_id = ?", (reviewee_id,))
        new_avg = cursor.fetchone()['avg_rating']
        cursor.execute("UPDATE users SET average_rating = ? WHERE id = ?", (new_avg, reviewee_id))

        # Update reviewee's total sales count
        cursor.execute("UPDATE users SET total_sales = total_sales + 1 WHERE id = ?", (reviewee_id,))

        db.commit()

    @staticmethod
    def get_user_reviews(db, user_id):
        """Get all reviews for a user (either as reviewee or reviewer)"""
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM reviews WHERE reviewee_id = ? OR reviewer_id = ? ORDER BY created_at DESC",
            (user_id, user_id)
        )
        return [dict(r) for r in cursor.fetchall()]
