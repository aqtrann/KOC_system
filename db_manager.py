import sqlite3
from pathlib import Path
import config
from metrics_utils import normalize_count_text, normalize_gmv_text

# Tự động di chuyển DB cũ (ciloa_leads -> koc_leads)
BASE_DIR = Path(__file__).resolve().parent
OLD_DB_PATH = BASE_DIR / "ciloa_leads.db"
NEW_DB_PATH = Path(config.DB_PATH)

if OLD_DB_PATH.exists() and not NEW_DB_PATH.exists():
    try:
        import shutil
        shutil.move(str(OLD_DB_PATH), str(NEW_DB_PATH))
        print(f"[OK] Renamed database: {OLD_DB_PATH.name} -> {NEW_DB_PATH.name}")
    except Exception as e:
        print(f"[!] Error renaming DB: {e}")

# Tự động di chuyển DB test cũ nếu có
OLD_DB_TEST_PATH = BASE_DIR / "ciloa_leads_test.db"
NEW_DB_TEST_PATH = BASE_DIR / "koc_leads_test.db"
if OLD_DB_TEST_PATH.exists() and not NEW_DB_TEST_PATH.exists():
    try:
        import shutil
        shutil.move(str(OLD_DB_TEST_PATH), str(NEW_DB_TEST_PATH))
        print(f"[OK] Renamed test database: {OLD_DB_TEST_PATH.name} -> {NEW_DB_TEST_PATH.name}")
    except Exception as e:
        print(f"[!] Error renaming test DB: {e}")

DB_PATH = NEW_DB_PATH


def connect_db():
    conn = sqlite3.connect(str(DB_PATH), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn


def get_leads_table():
    project = getattr(config, "ACTIVE_PROJECT", "ciloa")
    return "leads_harbjoen" if project == "bot_giat" else "leads_ciloa"


def get_reminders_table():
    project = getattr(config, "ACTIVE_PROJECT", "ciloa")
    return "zalo_reminders_harbjoen" if project == "bot_giat" else "zalo_reminders_ciloa"


def init_db():
    with connect_db() as conn:
        c = conn.cursor()
        # Tự động di chuyển dữ liệu cũ sang tên bảng chuẩn leads_[tên thương hiệu]
        rename_pairs = [
            ("leads", "leads_ciloa"),
            ("zalo_reminders", "zalo_reminders_ciloa"),
            ("leads_bot_giat", "leads_harbjoen"),
            ("zalo_reminders_bot_giat", "zalo_reminders_harbjoen")
        ]
        for old_table, new_table in rename_pairs:
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (old_table,))
            old_exists = c.fetchone()
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (new_table,))
            new_exists = c.fetchone()
            if old_exists and not new_exists:
                try:
                    c.execute(f"ALTER TABLE {old_table} RENAME TO {new_table}")
                    print(f"[OK] Renamed table: {old_table} -> {new_table}")
                except Exception as e:
                    print(f"[!] Error renaming table {old_table} to {new_table}: {e}")

        # Khởi tạo bảng cho cả 2 dự án (ciloa và bot_giat)
        for suffix in ["_ciloa", "_harbjoen"]:
            leads_table = f"leads{suffix}"
            reminders_table = f"zalo_reminders{suffix}"
            
            c.execute(
                f'''
                CREATE TABLE IF NOT EXISTS {leads_table} (
                    username TEXT PRIMARY KEY,
                    display_name TEXT,
                    profile_url TEXT,
                    followers INTEGER,
                    following INTEGER,
                    likes INTEGER,
                    videos INTEGER,
                    bio TEXT,
                    is_verified TEXT,
                    phone TEXT,
                    email TEXT,
                    zalo_status TEXT DEFAULT 'pending',
                    email_status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    gmv TEXT,
                    products_sold TEXT
                )
                '''
            )
            c.execute(
                f'''
                CREATE TABLE IF NOT EXISTS {reminders_table} (
                    username TEXT PRIMARY KEY,
                    reminder_count INTEGER DEFAULT 0,
                    last_reminder_date TEXT,
                    is_admin_notified INTEGER DEFAULT 0
                )
                '''
            )
            for column_sql in [
                f"ALTER TABLE {leads_table} ADD COLUMN is_live TEXT DEFAULT 'offline'",
                f"ALTER TABLE {leads_table} ADD COLUMN tiktok_msg_status TEXT DEFAULT 'pending'",
                f"ALTER TABLE {leads_table} ADD COLUMN phone_checked INTEGER DEFAULT 0",
                f"ALTER TABLE {leads_table} ADD COLUMN gmv TEXT",
                f"ALTER TABLE {leads_table} ADD COLUMN products_sold TEXT",
            ]:
                try:
                    c.execute(column_sql)
                except sqlite3.OperationalError:
                    pass


def exists(username):
    table = get_leads_table()
    with connect_db() as conn:
        row = conn.execute(f"SELECT 1 FROM {table} WHERE username = ?", (username,)).fetchone()
        return row is not None


def add_lead(username, display_name, profile_url, followers, following, likes, videos, bio, is_verified, phone, email, is_live, gmv=None, products_sold=None):
    table = get_leads_table()
    try:
        normalized_gmv = normalize_gmv_text(gmv)
        normalized_products_sold = normalize_count_text(products_sold)
        with connect_db() as conn:
            conn.execute(
                f'''
                INSERT INTO {table} (username, display_name, profile_url, followers, following, likes, videos, bio, is_verified, phone, email, is_live, gmv, products_sold)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (username, display_name, profile_url, followers, following, likes, videos, bio, str(is_verified), phone, email, is_live, normalized_gmv, normalized_products_sold),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_pending_zalo():
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT username, phone, display_name FROM {table} WHERE phone != '' AND zalo_status = 'pending' LIMIT 1"
        ).fetchone()


def get_pending_zalo_count():
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE phone != '' AND phone IS NOT NULL AND zalo_status = 'pending'"
        ).fetchone()[0]


def update_zalo_status(username, status, phone_str=None):
    table = get_leads_table()
    with connect_db() as conn:
        if phone_str and status == 'sent':
            pattern1 = f"{phone_str},%"
            pattern2 = f"%,{phone_str},%"
            pattern3 = f"%,{phone_str}"
            conn.execute(
                f"""
                UPDATE {table}
                SET zalo_status = ?
                WHERE phone = ? OR phone LIKE ? OR phone LIKE ? OR phone LIKE ?
                """,
                (status, phone_str, pattern1, pattern2, pattern3),
            )
            conn.execute(f"UPDATE {table} SET zalo_status = ? WHERE username = ?", (status, username))
        else:
            conn.execute(f"UPDATE {table} SET zalo_status = ? WHERE username = ?", (status, username))


def get_pending_email():
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT username, email, display_name FROM {table} WHERE email != '' AND email_status = 'pending' LIMIT 1"
        ).fetchone()


def get_pending_email_count():
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE email != '' AND email IS NOT NULL AND email_status = 'pending'"
        ).fetchone()[0]


def update_email_status(username, status):
    table = get_leads_table()
    with connect_db() as conn:
        conn.execute(f"UPDATE {table} SET email_status = ? WHERE username = ?", (status, username))


def get_pending_tiktok_msg():
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT username, display_name FROM {table} WHERE (phone = '' OR phone IS NULL) AND (email = '' OR email IS NULL) AND tiktok_msg_status = 'pending' LIMIT 1"
        ).fetchone()


def update_tiktok_msg_status(username, status):
    table = get_leads_table()
    with connect_db() as conn:
        conn.execute(f"UPDATE {table} SET tiktok_msg_status = ? WHERE username = ?", (status, username))


def get_reminder_status(username):
    table = get_reminders_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT reminder_count, last_reminder_date, is_admin_notified FROM {table} WHERE username = ?",
            (username,),
        ).fetchone()


def update_reminder_status(username, count, date_str, is_notified=0):
    table = get_reminders_table()
    with connect_db() as conn:
        conn.execute(
            f'''
            INSERT INTO {table} (username, reminder_count, last_reminder_date, is_admin_notified)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                reminder_count = excluded.reminder_count,
                last_reminder_date = excluded.last_reminder_date,
                is_admin_notified = excluded.is_admin_notified
            ''',
            (username, count, date_str, is_notified),
        )


def get_lead_by_username(username):
    table = get_leads_table()
    with connect_db() as conn:
        return conn.execute(
            f"SELECT display_name, phone FROM {table} WHERE username = ?",
            (username,),
        ).fetchone()


def reset_inactive_reminders(active_usernames):
    table = get_reminders_table()
    with connect_db() as conn:
        rows = conn.execute(
            f"SELECT username FROM {table} WHERE reminder_count > 0 OR is_admin_notified = 1"
        ).fetchall()
        reminded_users = [row[0] for row in rows]
        users_to_reset = [u for u in reminded_users if u not in active_usernames]

        if users_to_reset:
            print(f" -> Dang reset {len(users_to_reset)} ID khong con trong Sheet...")
            conn.executemany(
                f"UPDATE {table} SET reminder_count = 0, last_reminder_date = NULL, is_admin_notified = 0 WHERE username = ?",
                [(u,) for u in users_to_reset],
            )


def retry_failed_tiktok_msgs():
    table = get_leads_table()
    with connect_db() as conn:
        conn.execute(f"UPDATE {table} SET tiktok_msg_status = 'pending' WHERE tiktok_msg_status = 'failed'")
        return conn.total_changes
