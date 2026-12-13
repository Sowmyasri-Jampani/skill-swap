import os
import sqlite3
import ssl
from contextlib import contextmanager
from urllib.parse import unquote, urlparse
import psycopg2
import psycopg2.extras
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

POPULAR_SKILLS = [
    ("Python", "Programming"),
    ("Java", "Programming"),
    ("Web Development", "Programming"),
    ("JavaScript", "Programming"),
    ("SQL & Databases", "Data"),
    ("Data Science", "Data"),
    ("Graphic Designing", "Design"),
    ("UI/UX Design", "Design"),
    ("English Communication", "Communication"),
    ("Public Speaking", "Communication"),
    ("Video Editing", "Media"),
    ("Excel & Analytics", "Business"),
]

MYSQL_SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(190) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        college VARCHAR(180) NOT NULL DEFAULT '',
        department VARCHAR(120) NOT NULL DEFAULT '',
        year_of_study VARCHAR(40) NOT NULL DEFAULT '',
        bio TEXT,
        availability VARCHAR(180) NOT NULL DEFAULT 'Flexible / Weekends',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS skills (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL UNIQUE,
        category VARCHAR(80) NOT NULL DEFAULT 'General',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS user_skills (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        skill_id INT NOT NULL,
        skill_type ENUM('teach', 'learn') NOT NULL,
        proficiency VARCHAR(30) NOT NULL DEFAULT 'Beginner',
        notes VARCHAR(255) NOT NULL DEFAULT '',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uq_user_skill_type (user_id, skill_id, skill_type),
        CONSTRAINT fk_user_skills_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_user_skills_skill FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS connections (
        id INT AUTO_INCREMENT PRIMARY KEY,
        sender_id INT NOT NULL,
        receiver_id INT NOT NULL,
        skill_topic VARCHAR(100) NOT NULL DEFAULT '',
        message TEXT,
        status ENUM('pending', 'accepted', 'rejected') NOT NULL DEFAULT 'pending',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_conn_sender FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_conn_receiver FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id INT AUTO_INCREMENT PRIMARY KEY,
        connection_id INT NOT NULL,
        sender_id INT NOT NULL,
        receiver_id INT NOT NULL,
        body TEXT NOT NULL,
        is_read TINYINT(1) NOT NULL DEFAULT 0,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_msg_connection FOREIGN KEY (connection_id) REFERENCES connections(id) ON DELETE CASCADE,
        CONSTRAINT fk_msg_sender FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_msg_receiver FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_sessions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        connection_id INT NOT NULL,
        requester_id INT NOT NULL,
        partner_id INT NOT NULL,
        title VARCHAR(150) NOT NULL,
        skill_topic VARCHAR(100) NOT NULL,
        scheduled_at DATETIME NOT NULL,
        duration_minutes INT NOT NULL DEFAULT 60,
        mode ENUM('Online', 'In-Person') NOT NULL DEFAULT 'Online',
        meeting_link VARCHAR(255) NOT NULL DEFAULT '',
        notes TEXT,
        status ENUM('pending', 'confirmed', 'completed', 'cancelled', 'declined') NOT NULL DEFAULT 'pending',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_session_connection FOREIGN KEY (connection_id) REFERENCES connections(id) ON DELETE CASCADE,
        CONSTRAINT fk_session_requester FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_session_partner FOREIGN KEY (partner_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS reviews (
        id INT AUTO_INCREMENT PRIMARY KEY,
        session_id INT NOT NULL,
        reviewer_id INT NOT NULL,
        reviewee_id INT NOT NULL,
        rating TINYINT NOT NULL,
        comment TEXT,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uq_review_session_reviewer (session_id, reviewer_id),
        CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),
        CONSTRAINT fk_review_session FOREIGN KEY (session_id) REFERENCES learning_sessions(id) ON DELETE CASCADE,
        CONSTRAINT fk_review_reviewer FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_reviewee FOREIGN KEY (reviewee_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
]

POSTGRES_SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(190) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        college VARCHAR(180) NOT NULL DEFAULT '',
        department VARCHAR(120) NOT NULL DEFAULT '',
        year_of_study VARCHAR(40) NOT NULL DEFAULT '',
        bio TEXT DEFAULT '',
        availability VARCHAR(180) NOT NULL DEFAULT 'Flexible / Weekends',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS skills (
        id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL UNIQUE,
        category VARCHAR(80) NOT NULL DEFAULT 'General',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_skills (
        id SERIAL PRIMARY KEY,
        user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill_id INT NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
        skill_type VARCHAR(10) NOT NULL CHECK (skill_type IN ('teach', 'learn')),
        proficiency VARCHAR(30) NOT NULL DEFAULT 'Beginner',
        notes VARCHAR(255) NOT NULL DEFAULT '',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (user_id, skill_id, skill_type)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS connections (
        id SERIAL PRIMARY KEY,
        sender_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        receiver_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill_topic VARCHAR(100) NOT NULL DEFAULT '',
        message TEXT DEFAULT '',
        status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id SERIAL PRIMARY KEY,
        connection_id INT NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
        sender_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        receiver_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        body TEXT NOT NULL,
        is_read SMALLINT NOT NULL DEFAULT 0,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_sessions (
        id SERIAL PRIMARY KEY,
        connection_id INT NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
        requester_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        partner_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title VARCHAR(150) NOT NULL,
        skill_topic VARCHAR(100) NOT NULL,
        scheduled_at TIMESTAMP NOT NULL,
        duration_minutes INT NOT NULL DEFAULT 60,
        mode VARCHAR(20) NOT NULL DEFAULT 'Online' CHECK (mode IN ('Online', 'In-Person')),
        meeting_link VARCHAR(255) NOT NULL DEFAULT '',
        notes TEXT DEFAULT '',
        status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled', 'declined')),
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reviews (
        id SERIAL PRIMARY KEY,
        session_id INT NOT NULL REFERENCES learning_sessions(id) ON DELETE CASCADE,
        reviewer_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        reviewee_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
        comment TEXT DEFAULT '',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (session_id, reviewer_id)
    )
    """,
]

SQLITE_SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        college TEXT NOT NULL DEFAULT '',
        department TEXT NOT NULL DEFAULT '',
        year_of_study TEXT NOT NULL DEFAULT '',
        bio TEXT DEFAULT '',
        availability TEXT NOT NULL DEFAULT 'Flexible / Weekends',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        category TEXT NOT NULL DEFAULT 'General',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
        skill_type TEXT NOT NULL CHECK (skill_type IN ('teach', 'learn')),
        proficiency TEXT NOT NULL DEFAULT 'Beginner',
        notes TEXT NOT NULL DEFAULT '',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (user_id, skill_id, skill_type)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS connections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        receiver_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill_topic TEXT NOT NULL DEFAULT '',
        message TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        connection_id INTEGER NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
        sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        receiver_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        body TEXT NOT NULL,
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        connection_id INTEGER NOT NULL REFERENCES connections(id) ON DELETE CASCADE,
        requester_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        partner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        skill_topic TEXT NOT NULL,
        scheduled_at TIMESTAMP NOT NULL,
        duration_minutes INTEGER NOT NULL DEFAULT 60,
        mode TEXT NOT NULL DEFAULT 'Online' CHECK (mode IN ('Online', 'In-Person')),
        meeting_link TEXT NOT NULL DEFAULT '',
        notes TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled', 'declined')),
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL REFERENCES learning_sessions(id) ON DELETE CASCADE,
        reviewer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        reviewee_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
        comment TEXT DEFAULT '',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (session_id, reviewer_id)
    )
    """,
]


class _SQLiteDictCursor:
    """Thin wrapper making sqlite3 behave like PyMySQL/psycopg2 (%s placeholders + dict rows)."""

    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql, params=None):
        q = sql.replace("%s", "?")
        if params is None:
            return self._cur.execute(q)
        return self._cur.execute(q, tuple(params))

    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]

    @property
    def lastrowid(self):
        return self._cur.lastrowid

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self._cur.close()


class _SQLiteConnWrapper:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return _SQLiteDictCursor(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def _as_bool(val, default=False):
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _read_secrets():
    try:
        import streamlit as st
        return dict(st.secrets)
    except Exception:
        return {}


def get_db_config():
    """
    Detect database backend automatically:
    1. PostgreSQL if database_url starts with postgres:// / postgresql://, or [postgres] secret exists
    2. MySQL if database_url starts with mysql://, or [mysql] secret exists, or DB_HOST/DB_PASSWORD env is set
    3. Local SQLite (skillswap.db) fallback when no external DB is configured
    """
    secrets = _read_secrets()
    db_url = (
        secrets.get("database_url")
        or secrets.get("DATABASE_URL")
        or os.environ.get("DATABASE_URL", "")
    ).strip()

    if db_url.startswith(("postgres://", "postgresql://")):
        return {"backend": "postgres", "url": db_url, "auto_init_db": True}

    if "postgres" in secrets:
        pg = dict(secrets["postgres"])
        return {
            "backend": "postgres",
            "host": pg.get("host"),
            "port": int(pg.get("port", 5432)),
            "user": pg.get("user"),
            "password": pg.get("password", ""),
            "database": pg.get("database", "postgres"),
            "sslmode": pg.get("sslmode", "require"),
            "auto_init_db": _as_bool(pg.get("auto_init_db"), True),
        }

    if db_url.startswith("mysql://"):
        parsed = urlparse(db_url)
        return {
            "backend": "mysql",
            "host": parsed.hostname or "127.0.0.1",
            "port": parsed.port or 3306,
            "user": unquote(parsed.username or "root"),
            "password": unquote(parsed.password or ""),
            "database": parsed.path.lstrip("/") or "skillswap",
            "ssl": _as_bool(os.environ.get("DB_SSL"), False),
            "auto_init_db": True,
        }

    if "mysql" in secrets:
        my = dict(secrets["mysql"])
        return {
            "backend": "mysql",
            "host": my.get("host", "127.0.0.1"),
            "port": int(my.get("port", 3306)),
            "user": my.get("user", "root"),
            "password": my.get("password", ""),
            "database": my.get("database", "skillswap"),
            "ssl": _as_bool(my.get("ssl"), False),
            "auto_init_db": _as_bool(my.get("auto_init_db"), True),
        }

    env_host = os.environ.get("DB_HOST", "").strip()
    env_pw = os.environ.get("DB_PASSWORD", "").strip()
    placeholders = {"", "your_mysql_password", "your-cloud-mysql-password", "your-db-password"}
    if os.environ.get("DB_BACKEND", "").lower() == "mysql" or (env_host and env_pw not in placeholders):
        return {
            "backend": "mysql",
            "host": env_host or "127.0.0.1",
            "port": int(os.environ.get("DB_PORT", 3306)),
            "user": os.environ.get("DB_USER", "root"),
            "password": env_pw,
            "database": os.environ.get("DB_NAME", "skillswap"),
            "ssl": _as_bool(os.environ.get("DB_SSL"), False),
            "auto_init_db": _as_bool(os.environ.get("AUTO_INIT_DB"), True),
        }

    sqlite_path = os.environ.get(
        "SQLITE_PATH",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "skillswap.db"),
    )
    return {"backend": "sqlite", "path": sqlite_path, "auto_init_db": True}


def get_backend_label():
    backend = get_db_config()["backend"]
    if backend == "postgres":
        return "PostgreSQL (Cloud)"
    if backend == "mysql":
        return "MySQL"
    return "SQLite (Zero-Config Local)"


def _open_connection(cfg, include_db=True):
    backend = cfg["backend"]
    if backend == "postgres":
        if cfg.get("url"):
            return psycopg2.connect(cfg["url"], cursor_factory=psycopg2.extras.RealDictCursor)
        return psycopg2.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            dbname=cfg["database"],
            sslmode=cfg.get("sslmode", "require"),
            cursor_factory=psycopg2.extras.RealDictCursor,
        )

    if backend == "mysql":
        kwargs = {
            "host": cfg["host"],
            "port": int(cfg["port"]),
            "user": cfg["user"],
            "password": cfg["password"],
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": False,
            "connect_timeout": 10,
        }
        if include_db:
            kwargs["database"] = cfg["database"]
        if cfg.get("ssl"):
            kwargs["ssl"] = ssl.create_default_context()
        return pymysql.connect(**kwargs)

    conn = sqlite3.connect(cfg["path"], check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return _SQLiteConnWrapper(conn)


@contextmanager
def db_conn():
    cfg = get_db_config()
    conn = _open_connection(cfg, include_db=True)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _insert_returning_id(cur, backend, sql, params):
    if backend == "postgres":
        cur.execute(sql + " RETURNING id", params)
        return cur.fetchone()["id"]
    cur.execute(sql, params)
    return cur.lastrowid


def init_database():
    cfg = get_db_config()
    if not cfg.get("auto_init_db", True):
        return
    backend = cfg["backend"]

    if backend == "mysql":
        db_name = cfg["database"].replace("`", "")
        try:
            conn = _open_connection(cfg, include_db=False)
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                conn.commit()
            finally:
                conn.close()
        except pymysql.MySQLError:
            pass
        statements = MYSQL_SCHEMA
    elif backend == "postgres":
        statements = POSTGRES_SCHEMA
    else:
        statements = SQLITE_SCHEMA

    with db_conn() as conn:
        with conn.cursor() as cur:
            for stmt in statements:
                cur.execute(stmt)
            for name, category in POPULAR_SKILLS:
                if backend == "postgres":
                    cur.execute(
                        "INSERT INTO skills (name, category) VALUES (%s, %s) ON CONFLICT (name) DO NOTHING",
                        (name, category),
                    )
                elif backend == "sqlite":
                    cur.execute(
                        "INSERT OR IGNORE INTO skills (name, category) VALUES (%s, %s)",
                        (name, category),
                    )
                else:
                    cur.execute(
                        "INSERT IGNORE INTO skills (name, category) VALUES (%s, %s)",
                        (name, category),
                    )
    seed_demo_data()


def seed_demo_data():
    """Seed sample student accounts, skills, connections, messages, and reviews if users table is empty."""
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            if cur.fetchone()["cnt"] > 0:
                return

    ananya_id = register_user(
        "Ananya Sharma",
        "ananya@skillswap.edu",
        "Demo@123",
        "IIT Madras",
        "Computer Science",
        "4th Year",
        "Love building Python backends and web apps. Happy to help beginners!",
    )
    rohan_id = register_user(
        "Rohan Verma",
        "rohan@skillswap.edu",
        "Demo@123",
        "Delhi University",
        "BBA",
        "2nd Year",
        "Beginner eager to learn Python and improve communication skills.",
    )
    priya_id = register_user(
        "Priya Nair",
        "priya@skillswap.edu",
        "Demo@123",
        "NIT Trichy",
        "Design & Media",
        "3rd Year",
        "UI/UX & Graphic Design enthusiast looking to learn Java fundamentals.",
    )

    add_user_skill(ananya_id, "Python", "teach", "Advanced")
    add_user_skill(ananya_id, "Web Development", "teach", "Intermediate")
    add_user_skill(ananya_id, "UI/UX Design", "learn", "Beginner")

    add_user_skill(rohan_id, "Python", "learn", "Beginner")
    add_user_skill(rohan_id, "English Communication", "learn", "Intermediate")

    add_user_skill(priya_id, "Graphic Designing", "teach", "Advanced")
    add_user_skill(priya_id, "UI/UX Design", "teach", "Advanced")
    add_user_skill(priya_id, "English Communication", "teach", "Expert")
    add_user_skill(priya_id, "Java", "learn", "Beginner")

    backend = get_db_config()["backend"]
    with db_conn() as conn:
        with conn.cursor() as cur:
            # Accepted connection between Rohan and Ananya + starter chat
            conn_ar = _insert_returning_id(
                cur,
                backend,
                """
                INSERT INTO connections (sender_id, receiver_id, skill_topic, message, status)
                VALUES (%s, %s, %s, %s, 'accepted')
                """,
                (rohan_id, ananya_id, "Python", "Hi Ananya! Would love to learn Python basics from you."),
            )
            cur.execute(
                "INSERT INTO messages (connection_id, sender_id, receiver_id, body) VALUES (%s, %s, %s, %s)",
                (conn_ar, rohan_id, ananya_id, "Hi Ananya! Thanks for connecting. When are you free for our first Python session?"),
            )
            cur.execute(
                "INSERT INTO messages (connection_id, sender_id, receiver_id, body) VALUES (%s, %s, %s, %s)",
                (conn_ar, ananya_id, rohan_id, "Hey Rohan! I am free this Saturday at 6 PM. Feel free to schedule a session!"),
            )

            # Accepted connection between Priya and Ananya + completed session + 5-star review
            conn_pa = _insert_returning_id(
                cur,
                backend,
                """
                INSERT INTO connections (sender_id, receiver_id, skill_topic, message, status)
                VALUES (%s, %s, %s, %s, 'accepted')
                """,
                (priya_id, ananya_id, "UI/UX Design", "Let's swap UI/UX and Python tips!"),
            )
            sess_id = _insert_returning_id(
                cur,
                backend,
                """
                INSERT INTO learning_sessions
                    (connection_id, requester_id, partner_id, title, skill_topic, scheduled_at,
                     duration_minutes, mode, meeting_link, notes, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'Online', %s, %s, 'completed')
                """,
                (
                    conn_pa,
                    priya_id,
                    ananya_id,
                    "Python & Flask API Basics",
                    "Python",
                    "2026-12-01 18:00:00",
                    60,
                    "https://meet.google.com/skillswap-demo",
                    "Covered variables, loops, and Flask routing.",
                ),
            )
            cur.execute(
                "INSERT INTO reviews (session_id, reviewer_id, reviewee_id, rating, comment) VALUES (%s, %s, %s, %s, %s)",
                (sess_id, priya_id, ananya_id, 5, "Very patient and clear explanations!"),
            )

            # Pending request from Priya to Rohan
            cur.execute(
                """
                INSERT INTO connections (sender_id, receiver_id, skill_topic, message, status)
                VALUES (%s, %s, %s, %s, 'pending')
                """,
                (priya_id, rohan_id, "English Communication", "Happy to practice English speaking together!"),
            )


# -------------------------
# Auth & User Queries
# -------------------------

def get_user_by_email(email):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(%s)", (email.strip(),))
            return cur.fetchone()


def get_user_by_id(user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.*,
                       COALESCE(r.avg_rating, 0) AS avg_rating,
                       COALESCE(r.review_count, 0) AS review_count
                FROM users u
                LEFT JOIN (
                    SELECT reviewee_id,
                           ROUND(AVG(rating), 1) AS avg_rating,
                           COUNT(*) AS review_count
                    FROM reviews
                    GROUP BY reviewee_id
                ) r ON r.reviewee_id = u.id
                WHERE u.id = %s
                """,
                (user_id,),
            )
            return cur.fetchone()


def register_user(full_name, email, password, college, department="", year_of_study="", bio=""):
    pw_hash = generate_password_hash(password)
    backend = get_db_config()["backend"]
    with db_conn() as conn:
        with conn.cursor() as cur:
            return _insert_returning_id(
                cur,
                backend,
                """
                INSERT INTO users (full_name, email, password_hash, college, department, year_of_study, bio)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    full_name.strip(),
                    email.strip().lower(),
                    pw_hash,
                    college.strip(),
                    department.strip(),
                    year_of_study.strip(),
                    bio.strip(),
                ),
            )


def authenticate_user(email, password):
    user = get_user_by_email(email)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


def update_profile(user_id, full_name, college, department, year_of_study, bio, availability):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET full_name = %s, college = %s, department = %s,
                    year_of_study = %s, bio = %s, availability = %s
                WHERE id = %s
                """,
                (
                    full_name.strip(),
                    college.strip(),
                    department.strip(),
                    year_of_study.strip(),
                    bio.strip(),
                    availability.strip() or "Flexible / Weekends",
                    user_id,
                ),
            )


# -------------------------
# Skills Queries
# -------------------------

def get_all_skills():
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, category FROM skills ORDER BY name ASC")
            return cur.fetchall()


def get_user_skills(user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT us.id, s.name AS skill_name, us.skill_type, us.proficiency
                FROM user_skills us
                JOIN skills s ON s.id = us.skill_id
                WHERE us.user_id = %s
                ORDER BY us.skill_type ASC, s.name ASC
                """,
                (user_id,),
            )
            rows = cur.fetchall()
    return {
        "teach": [r for r in rows if r["skill_type"] == "teach"],
        "learn": [r for r in rows if r["skill_type"] == "learn"],
    }


def add_user_skill(user_id, skill_name, skill_type, proficiency="Beginner"):
    clean = " ".join(skill_name.strip().split())
    if not clean or skill_type not in ("teach", "learn"):
        return False, "Please enter a valid skill name."

    backend = get_db_config()["backend"]
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM skills WHERE LOWER(name) = LOWER(%s)", (clean,))
            sk = cur.fetchone()
            if sk:
                skill_id = sk["id"]
            else:
                skill_id = _insert_returning_id(
                    cur,
                    backend,
                    "INSERT INTO skills (name, category) VALUES (%s, 'General')",
                    (clean,),
                )

            cur.execute(
                "SELECT id FROM user_skills WHERE user_id = %s AND skill_id = %s AND skill_type = %s",
                (user_id, skill_id, skill_type),
            )
            if cur.fetchone():
                return False, f"'{clean}' is already in your list."

            cur.execute(
                "INSERT INTO user_skills (user_id, skill_id, skill_type, proficiency) VALUES (%s, %s, %s, %s)",
                (user_id, skill_id, skill_type, proficiency),
            )
    return True, f"Added '{clean}'!"


def remove_user_skill(user_id, user_skill_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM user_skills WHERE id = %s AND user_id = %s", (user_skill_id, user_id))


# -------------------------
# Partner Search & Connections
# -------------------------

def search_partners(current_user_id, query="", filter_mode="all", college_filter=""):
    sql = """
        SELECT DISTINCT u.id, u.full_name, u.college, u.department, u.year_of_study,
               u.bio, u.availability, u.created_at,
               COALESCE(rev.avg_rating, 0) AS avg_rating,
               COALESCE(rev.review_count, 0) AS review_count
        FROM users u
        LEFT JOIN (
            SELECT reviewee_id, ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS review_count
            FROM reviews GROUP BY reviewee_id
        ) rev ON rev.reviewee_id = u.id
        LEFT JOIN user_skills us ON us.user_id = u.id
        LEFT JOIN skills s ON s.id = us.skill_id
        WHERE u.id != %s
    """
    params = [current_user_id]
    q = query.strip()
    if q:
        like_q = f"%{q}%"
        if filter_mode in ("teach", "learn"):
            sql += " AND (us.skill_type = %s AND LOWER(s.name) LIKE LOWER(%s))"
            params.extend([filter_mode, like_q])
        else:
            sql += " AND (LOWER(s.name) LIKE LOWER(%s) OR LOWER(u.full_name) LIKE LOWER(%s) OR LOWER(u.college) LIKE LOWER(%s) OR LOWER(u.bio) LIKE LOWER(%s))"
            params.extend([like_q, like_q, like_q, like_q])
    elif filter_mode in ("teach", "learn"):
        sql += " AND us.skill_type = %s"
        params.append(filter_mode)

    if college_filter.strip():
        sql += " AND LOWER(u.college) LIKE LOWER(%s)"
        params.append(f"%{college_filter.strip()}%")

    if filter_mode == "match":
        sql += """
            AND (
                u.id IN (
                    SELECT us_o.user_id FROM user_skills us_o
                    JOIN user_skills us_m ON us_m.skill_id = us_o.skill_id
                    WHERE us_m.user_id = %s AND us_m.skill_type = 'learn' AND us_o.skill_type = 'teach'
                )
                OR u.id IN (
                    SELECT us_o.user_id FROM user_skills us_o
                    JOIN user_skills us_m ON us_m.skill_id = us_o.skill_id
                    WHERE us_m.user_id = %s AND us_m.skill_type = 'teach' AND us_o.skill_type = 'learn'
                )
            )
        """
        params.extend([current_user_id, current_user_id])

    sql += " ORDER BY avg_rating DESC, review_count DESC, u.created_at DESC LIMIT 60"

    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            partners = cur.fetchall()
            if not partners:
                return []
            pids = [p["id"] for p in partners]
            ph = ",".join(["%s"] * len(pids))
            cur.execute(
                f"""
                SELECT us.user_id, s.name AS skill_name, us.skill_type, us.proficiency
                FROM user_skills us JOIN skills s ON s.id = us.skill_id
                WHERE us.user_id IN ({ph}) ORDER BY s.name ASC
                """,
                pids,
            )
            sk_rows = cur.fetchall()
            cur.execute(
                f"""
                SELECT id, sender_id, receiver_id, status FROM connections
                WHERE (sender_id = %s AND receiver_id IN ({ph}))
                   OR (receiver_id = %s AND sender_id IN ({ph}))
                ORDER BY updated_at DESC
                """,
                [current_user_id] + pids + [current_user_id] + pids,
            )
            c_rows = cur.fetchall()

    sk_map = {pid: {"teach": [], "learn": []} for pid in pids}
    for r in sk_rows:
        sk_map[r["user_id"]][r["skill_type"]].append(r)

    c_map = {}
    for c in c_rows:
        other = c["receiver_id"] if c["sender_id"] == current_user_id else c["sender_id"]
        if other not in c_map:
            c_map[other] = c

    for p in partners:
        p["teach_skills"] = sk_map[p["id"]]["teach"]
        p["learn_skills"] = sk_map[p["id"]]["learn"]
        p["connection"] = c_map.get(p["id"])
    return partners


def send_connection_request(sender_id, receiver_id, skill_topic="", message=""):
    if sender_id == receiver_id:
        return False, "You cannot connect with yourself."
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT * FROM connections
                WHERE (sender_id = %s AND receiver_id = %s)
                   OR (sender_id = %s AND receiver_id = %s)
                ORDER BY updated_at DESC LIMIT 1
                """,
                (sender_id, receiver_id, receiver_id, sender_id),
            )
            existing = cur.fetchone()
            if existing:
                if existing["status"] == "accepted":
                    return False, "You are already connected."
                if existing["status"] == "pending":
                    return False, "A request is already pending."
                cur.execute(
                    """
                    UPDATE connections
                    SET sender_id = %s, receiver_id = %s, skill_topic = %s,
                        message = %s, status = 'pending'
                    WHERE id = %s
                    """,
                    (sender_id, receiver_id, skill_topic.strip(), message.strip(), existing["id"]),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO connections (sender_id, receiver_id, skill_topic, message, status)
                    VALUES (%s, %s, %s, %s, 'pending')
                    """,
                    (sender_id, receiver_id, skill_topic.strip(), message.strip()),
                )
    return True, "Learning request sent!"


def respond_connection(connection_id, acting_user_id, action):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM connections WHERE id = %s", (connection_id,))
            c = cur.fetchone()
            if not c:
                return False, "Request not found."
            if action in ("accept", "reject"):
                if c["receiver_id"] != acting_user_id or c["status"] != "pending":
                    return False, "Unauthorized action."
                new_status = "accepted" if action == "accept" else "rejected"
                cur.execute("UPDATE connections SET status = %s WHERE id = %s", (new_status, connection_id))
                return True, f"Request {new_status}."
            if action == "cancel":
                if c["sender_id"] != acting_user_id or c["status"] != "pending":
                    return False, "Only the sender can cancel."
                cur.execute("DELETE FROM connections WHERE id = %s", (connection_id,))
                return True, "Request cancelled."
    return False, "Invalid action."


def get_connections_overview(user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.*, u.id AS other_id, u.full_name, u.college, u.department
                FROM connections c JOIN users u ON u.id = c.sender_id
                WHERE c.receiver_id = %s AND c.status = 'pending'
                ORDER BY c.created_at DESC
                """,
                (user_id,),
            )
            incoming = cur.fetchall()
            cur.execute(
                """
                SELECT c.*, u.id AS other_id, u.full_name, u.college
                FROM connections c JOIN users u ON u.id = c.receiver_id
                WHERE c.sender_id = %s AND c.status = 'pending'
                ORDER BY c.created_at DESC
                """,
                (user_id,),
            )
            outgoing = cur.fetchall()
            cur.execute(
                """
                SELECT c.id AS connection_id, c.skill_topic,
                       u.id AS partner_id, u.full_name, u.college, u.availability,
                       (SELECT COUNT(*) FROM messages m
                        WHERE m.connection_id = c.id AND m.receiver_id = %s AND m.is_read = 0) AS unread_count
                FROM connections c
                JOIN users u ON u.id = CASE WHEN c.sender_id = %s THEN c.receiver_id ELSE c.sender_id END
                WHERE (c.sender_id = %s OR c.receiver_id = %s) AND c.status = 'accepted'
                ORDER BY c.updated_at DESC
                """,
                (user_id, user_id, user_id, user_id),
            )
            accepted = cur.fetchall()
    return {"incoming": incoming, "outgoing": outgoing, "accepted": accepted}


# -------------------------
# Messaging Queries
# -------------------------

def get_messages(connection_id, user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM connections WHERE id = %s AND status = 'accepted'", (connection_id,))
            c = cur.fetchone()
            if not c or user_id not in (c["sender_id"], c["receiver_id"]):
                return []
            cur.execute(
                "UPDATE messages SET is_read = 1 WHERE connection_id = %s AND receiver_id = %s AND is_read = 0",
                (connection_id, user_id),
            )
            cur.execute(
                """
                SELECT m.*, u.full_name AS sender_name
                FROM messages m JOIN users u ON u.id = m.sender_id
                WHERE m.connection_id = %s
                ORDER BY m.created_at ASC, m.id ASC
                """,
                (connection_id,),
            )
            return cur.fetchall()


def post_message(connection_id, sender_id, body):
    text = body.strip()
    if not text:
        return False, "Message cannot be empty."
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM connections WHERE id = %s AND status = 'accepted'", (connection_id,))
            c = cur.fetchone()
            if not c or sender_id not in (c["sender_id"], c["receiver_id"]):
                return False, "You can only message connected partners."
            receiver_id = c["receiver_id"] if c["sender_id"] == sender_id else c["sender_id"]
            cur.execute(
                "INSERT INTO messages (connection_id, sender_id, receiver_id, body) VALUES (%s, %s, %s, %s)",
                (connection_id, sender_id, receiver_id, text),
            )
    return True, "Sent"


# -------------------------
# Sessions & Reviews Queries
# -------------------------

def schedule_session(connection_id, requester_id, title, skill_topic, scheduled_dt, duration_minutes, mode, meeting_link, notes):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM connections WHERE id = %s AND status = 'accepted'", (connection_id,))
            c = cur.fetchone()
            if not c or requester_id not in (c["sender_id"], c["receiver_id"]):
                return False, "You can only schedule sessions with connected partners."
            partner_id = c["receiver_id"] if c["sender_id"] == requester_id else c["sender_id"]
            cur.execute(
                """
                INSERT INTO learning_sessions
                    (connection_id, requester_id, partner_id, title, skill_topic, scheduled_at,
                     duration_minutes, mode, meeting_link, notes, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
                """,
                (
                    connection_id,
                    requester_id,
                    partner_id,
                    title.strip(),
                    skill_topic.strip(),
                    scheduled_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    int(duration_minutes),
                    mode,
                    meeting_link.strip(),
                    notes.strip(),
                ),
            )
    return True, "Learning session scheduled!"


def get_user_sessions(user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ls.*,
                       CASE WHEN ls.requester_id = %s THEN part.id ELSE req.id END AS other_user_id,
                       CASE WHEN ls.requester_id = %s THEN part.full_name ELSE req.full_name END AS other_user_name,
                       (SELECT id FROM reviews r WHERE r.session_id = ls.id AND r.reviewer_id = %s LIMIT 1) AS my_review_id
                FROM learning_sessions ls
                JOIN users req ON req.id = ls.requester_id
                JOIN users part ON part.id = ls.partner_id
                WHERE ls.requester_id = %s OR ls.partner_id = %s
                ORDER BY ls.scheduled_at DESC
                """,
                (user_id, user_id, user_id, user_id, user_id),
            )
            return cur.fetchall()


def update_session_status(session_id, user_id, new_status):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM learning_sessions WHERE id = %s", (session_id,))
            s = cur.fetchone()
            if not s or user_id not in (s["requester_id"], s["partner_id"]):
                return False, "Session not found."
            if new_status in ("confirmed", "declined") and s["partner_id"] != user_id:
                return False, "Only the invited partner can confirm or decline."
            cur.execute("UPDATE learning_sessions SET status = %s WHERE id = %s", (new_status, session_id))
    return True, f"Session marked as {new_status}."


def submit_review(session_id, reviewer_id, rating, comment):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM learning_sessions WHERE id = %s", (session_id,))
            s = cur.fetchone()
            if not s or s["status"] != "completed":
                return False, "Only completed sessions can be reviewed."
            if reviewer_id not in (s["requester_id"], s["partner_id"]):
                return False, "Unauthorized."
            reviewee_id = s["partner_id"] if s["requester_id"] == reviewer_id else s["requester_id"]
            cur.execute(
                "SELECT id FROM reviews WHERE session_id = %s AND reviewer_id = %s",
                (session_id, reviewer_id),
            )
            if cur.fetchone():
                return False, "You have already reviewed this session."
            cur.execute(
                "INSERT INTO reviews (session_id, reviewer_id, reviewee_id, rating, comment) VALUES (%s, %s, %s, %s, %s)",
                (session_id, reviewer_id, reviewee_id, int(rating), comment.strip()),
            )
    return True, "Review submitted!"


def get_reviews_for_user(user_id):
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.*, u.full_name AS reviewer_name, ls.skill_topic
                FROM reviews r
                JOIN users u ON u.id = r.reviewer_id
                JOIN learning_sessions ls ON ls.id = r.session_id
                WHERE r.reviewee_id = %s
                ORDER BY r.created_at DESC
                """,
                (user_id,),
            )
            return cur.fetchall()


def get_platform_stats():
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            students = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(DISTINCT skill_id) AS cnt FROM user_skills")
            active_skills = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM connections WHERE status = 'accepted'")
            connections = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM learning_sessions WHERE status IN ('confirmed', 'completed')")
            sessions = cur.fetchone()["cnt"]
    return {
        "students": students,
        "active_skills": active_skills,
        "connections": connections,
        "sessions": sessions,
    }
