from datetime import datetime, timedelta

class AdService:
    PRICES = {
        1: 5000,
        3: 12000,
        7: 25000,
        30: 80000
    }

    @staticmethod
    def create_campaign(db, advertiser_id, title, description, city, duration_days):
        base_price = AdService.PRICES.get(duration_days, 5000)
        # "Tout le Cameroun" (city = NULL) = multiplier ×3
        if city is None:
            final_price = base_price * 3
        else:
            final_price = base_price

        start_date = datetime.utcnow().isoformat()
        end_date = (datetime.utcnow() + timedelta(days=duration_days)).isoformat()

        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO ad_campaigns (advertiser_id, title, description, target_city, price_paid, duration_days, start_date, end_date, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (advertiser_id, title, description, city, final_price, duration_days, start_date, end_date)
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def get_active_ads(db, city=None):
        query = "SELECT * FROM ad_campaigns WHERE is_active = 1 AND end_date > ?"
        params = [datetime.utcnow().isoformat()]
        if city:
            query += " AND (target_city = ? OR target_city IS NULL)"
            params.append(city)
        else:
            query += " AND target_city IS NULL"

        cursor = db.cursor()
        cursor.execute(query, params)
        return [dict(r) for r in cursor.fetchall()]

    @staticmethod
    def track_click(db, ad_id):
        cursor = db.cursor()
        cursor.execute("UPDATE ad_campaigns SET clicks = clicks + 1 WHERE id = ?", (ad_id,))
        db.commit()

    @staticmethod
    def get_ads_by_city(db, city):
        """Get ads targeting a specific city (or all Cameroon if NULL)"""
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM ad_campaigns WHERE is_active = 1 AND (target_city = ? OR target_city IS NULL)",
            (city,)
        )
        return [dict(r) for r in cursor.fetchall()]
