"""
database.py — SQLite helpers for StyleAI
Uses isolation_level=None (autocommit) to prevent implicit transaction locking.
Every function opens → uses → closes its own connection.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "styleai.db")


def get_db():
    """Open a new connection in autocommit mode with a generous busy timeout."""
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False,
                           isolation_level=None)   # autocommit – no implicit transactions
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def init_db():
    conn = get_db()
    try:
        conn.execute("BEGIN")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                firebase_uid  TEXT PRIMARY KEY,
                email         TEXT UNIQUE NOT NULL,
                full_name     TEXT DEFAULT '',
                created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     TEXT NOT NULL UNIQUE,
                gender      TEXT,
                age_group   TEXT,
                height      REAL,
                weight      REAL,
                body_type   TEXT,
                usual_size  TEXT,
                FOREIGN KEY (user_id) REFERENCES users(firebase_uid)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       TEXT NOT NULL,
                outfit_id     TEXT,
                outfit_name   TEXT,
                platform      TEXT,
                platform_url  TEXT,
                price         INTEGER,
                image_path    TEXT,
                selected_size TEXT DEFAULT '',
                ordered_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(firebase_uid)
            )
        """)
        # Migrate: add selected_size if missing
        try:
            conn.execute("ALTER TABLE orders ADD COLUMN selected_size TEXT DEFAULT ''")
        except Exception:
            pass
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     TEXT NOT NULL,
                outfit_id   TEXT NOT NULL,
                outfit_name TEXT,
                rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                comment     TEXT DEFAULT '',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(firebase_uid)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wishlist (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     TEXT NOT NULL,
                outfit_id   TEXT NOT NULL,
                outfit_name TEXT,
                image_path  TEXT,
                price       INTEGER DEFAULT 0,
                platform    TEXT DEFAULT '',
                added_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, outfit_id),
                FOREIGN KEY (user_id) REFERENCES users(firebase_uid)
            )
        """)
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


# ── User ──────────────────────────────────────────────────────────────────────

def upsert_user(firebase_uid, email, full_name=""):
    conn = get_db()
    try:
        conn.execute("BEGIN")
        conn.execute("""
            INSERT INTO users (firebase_uid, email, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(firebase_uid) DO UPDATE SET
                email     = excluded.email,
                full_name = excluded.full_name
        """, (firebase_uid, email.strip().lower(), full_name.strip()))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_user(firebase_uid):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE firebase_uid = ?", (firebase_uid,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ── Profile ───────────────────────────────────────────────────────────────────

def get_profile(user_id):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_profile(user_id, gender, age_group, height, weight, body_type, usual_size):
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id FROM profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        conn.execute("BEGIN")
        if existing:
            conn.execute("""
                UPDATE profiles
                SET gender=?, age_group=?, height=?, weight=?, body_type=?, usual_size=?
                WHERE user_id=?
            """, (gender, age_group, float(height), float(weight),
                  body_type, usual_size, user_id))
        else:
            conn.execute("""
                INSERT INTO profiles
                    (user_id, gender, age_group, height, weight, body_type, usual_size)
                VALUES (?,?,?,?,?,?,?)
            """, (user_id, gender, age_group, float(height), float(weight),
                  body_type, usual_size))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


# ── Orders ────────────────────────────────────────────────────────────────────

def save_order(user_id, outfit_id, outfit_name, platform, platform_url, price, image_path="", selected_size=""):
    conn = get_db()
    try:
        conn.execute("BEGIN")
        conn.execute("""
            INSERT INTO orders
                (user_id, outfit_id, outfit_name, platform, platform_url, price, image_path, selected_size)
            VALUES (?,?,?,?,?,?,?,?)
        """, (user_id, outfit_id, outfit_name, platform, platform_url,
              int(price) if price else 0, image_path, selected_size or ""))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_user_orders(user_id):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY ordered_at DESC",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ── Feedback ──────────────────────────────────────────────────────────────────

def save_feedback(user_id, outfit_id, outfit_name, rating, comment=""):
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id FROM feedback WHERE user_id=? AND outfit_id=?",
            (user_id, outfit_id)
        ).fetchone()
        conn.execute("BEGIN")
        if existing:
            conn.execute("""
                UPDATE feedback
                SET rating=?, comment=?, created_at=CURRENT_TIMESTAMP
                WHERE user_id=? AND outfit_id=?
            """, (int(rating), comment.strip(), user_id, outfit_id))
        else:
            conn.execute("""
                INSERT INTO feedback (user_id, outfit_id, outfit_name, rating, comment)
                VALUES (?,?,?,?,?)
            """, (user_id, outfit_id, outfit_name, int(rating), comment.strip()))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_outfit_feedback(outfit_id):
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT f.rating, f.comment, f.created_at,
                   u.full_name, u.email
            FROM feedback f
            JOIN users u ON f.user_id = u.firebase_uid
            WHERE f.outfit_id = ?
            ORDER BY f.created_at DESC
        """, (outfit_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_user_feedback_for_outfit(user_id, outfit_id):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM feedback WHERE user_id=? AND outfit_id=?",
            (user_id, outfit_id)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_outfit_avg_rating(outfit_id):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT AVG(rating) as avg, COUNT(*) as cnt FROM feedback WHERE outfit_id=?",
            (outfit_id,)
        ).fetchone()
        avg = round(row["avg"], 1) if row and row["avg"] else None
        cnt = row["cnt"] if row else 0
        return avg, cnt
    finally:
        conn.close()


# ── Wishlist ──────────────────────────────────────────────────────────────────

def add_to_wishlist(user_id, outfit_id, outfit_name, image_path, price=0, platform=""):
    conn = get_db()
    try:
        conn.execute("BEGIN")
        conn.execute("""
            INSERT OR IGNORE INTO wishlist
                (user_id, outfit_id, outfit_name, image_path, price, platform)
            VALUES (?,?,?,?,?,?)
        """, (user_id, outfit_id, outfit_name, image_path,
              int(price) if price else 0, platform))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def remove_from_wishlist(user_id, outfit_id):
    conn = get_db()
    try:
        conn.execute("BEGIN")
        conn.execute(
            "DELETE FROM wishlist WHERE user_id=? AND outfit_id=?",
            (user_id, outfit_id)
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_wishlist(user_id):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM wishlist WHERE user_id=? ORDER BY added_at DESC",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_wishlist_ids(user_id):
    """Return a set of outfit_ids in the user's wishlist."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT outfit_id FROM wishlist WHERE user_id=?",
            (user_id,)
        ).fetchall()
        return {r["outfit_id"] for r in rows}
    finally:
        conn.close()
