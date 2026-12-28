import sqlite3
import bcrypt
from .config import settings

def get_db():
    conn = sqlite3.connect(settings.DATABASE_URL, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    conn = sqlite3.connect(settings.DATABASE_URL, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Users
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        phone TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        city TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        is_verified_seller INTEGER DEFAULT 0,
        subscription_expires_at TEXT,
        average_rating REAL DEFAULT 0,
        total_sales INTEGER DEFAULT 0,
        balance INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Categories
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL -- 'physical' or 'digital'
    )
    ''')

    # Physical Products
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products_physical (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        seller_id INTEGER,
        category_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        price INTEGER NOT NULL,
        stock INTEGER DEFAULT 1,
        weight REAL,
        dimensions TEXT,
        shipping_city TEXT,
        photos TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (seller_id) REFERENCES users (id)
    )
    ''')

    # Digital Products (max 30 Mo)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products_digital (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        seller_id INTEGER,
        category_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        price INTEGER NOT NULL,
        file_path TEXT,
        file_size INTEGER,
        cover_image TEXT,
        download_limit INTEGER DEFAULT 3,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (seller_id) REFERENCES users (id)
    )
    ''')

    # Migration : ajouter cover_image si la table existait déjà sans cette colonne
    try:
        cursor.execute("ALTER TABLE products_digital ADD COLUMN cover_image TEXT")
    except sqlite3.OperationalError:
        pass  # colonne déjà présente

    # Seed catégories par défaut si la table est vide
    cursor.execute("SELECT COUNT(*) as c FROM categories")
    if cursor.fetchone()['c'] == 0:
        default_cats = [
            ("Électronique", "physical"), ("Mode", "physical"), ("Maison", "physical"),
            ("Alimentation", "physical"), ("Autres", "physical"),
            ("E-books", "digital"), ("Formations", "digital"), ("Templates", "digital"),
            ("Logiciels", "digital")
        ]
        cursor.executemany(
            "INSERT INTO categories (name, type) VALUES (?, ?)",
            default_cats
        )

    # Seed admin par défaut si aucun admin n'existe
    cursor.execute("SELECT id FROM users WHERE email = 'jsongtama@gmail.com'")
    if cursor.fetchone() is None:
        hashed_pw = bcrypt.hashpw("NzinaAdmin!2026".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        cursor.execute('''
            INSERT INTO users (full_name, email, phone, city, role, is_verified_seller, password_hash, created_at)
            VALUES (?, ?, ?, ?, 'admin', 1, ?, datetime('now'))
        ''', ("Jason Admin", "jsongtama@gmail.com", "697291331", "Douala", hashed_pw))

    # Orders (statuts basiques, sans suivi photo d'expédition)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_number TEXT PRIMARY KEY,
        buyer_id INTEGER,
        seller_id INTEGER,
        total_amount INTEGER NOT NULL,
        commission_amount INTEGER NOT NULL,
        seller_amount INTEGER NOT NULL,
        status TEXT NOT NULL, -- 'en_attente_paiement', 'payé', 'expédié', 'livré', 'litige'
        payment_method TEXT DEFAULT 'notchpay',
        payment_status TEXT DEFAULT 'pending',
        delivery_address TEXT,
        phone TEXT,
        download_token TEXT UNIQUE,
        download_expires_at TEXT,
        download_limit INTEGER DEFAULT 3,
        download_count INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (buyer_id) REFERENCES users (id),
        FOREIGN KEY (seller_id) REFERENCES users (id)
    )
    ''')

    # Payments
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS payments (
        id TEXT PRIMARY KEY,
        order_id TEXT,
        amount INTEGER,
        method TEXT,
        status TEXT,
        notchpay_reference TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders (order_number)
    )
    ''')

    # Reviews
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT,
        reviewer_id INTEGER,
        reviewee_id INTEGER,
        rating INTEGER CHECK(rating >= 1 AND rating <= 5),
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders (order_number)
    )
    ''')

    # Subscriptions
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount INTEGER,
        start_date TEXT,
        end_date TEXT,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')

    # Nzina Ads
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS ad_campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        advertiser_id INTEGER,
        title TEXT,
        description TEXT,
        target_city TEXT,
        price_paid INTEGER,
        duration_days INTEGER,
        start_date TEXT,
        end_date TEXT,
        is_active INTEGER DEFAULT 1,
        impressions INTEGER DEFAULT 0,
        clicks INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (advertiser_id) REFERENCES users (id)
    )
    ''')

    conn.commit()
    conn.close()
