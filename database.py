import os
import sqlite3
import hashlib
from datetime import datetime
import streamlit as st

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None

DB_NAME = "emlak_veritabani.db"

def get_db_url():
    if "DATABASE_URL" in st.secrets:
        return st.secrets["DATABASE_URL"]
    return os.environ.get("DATABASE_URL")

def is_postgres():
    return bool(get_db_url())

def get_connection():
    db_url = get_db_url()
    if db_url and psycopg2:
        conn = psycopg2.connect(db_url, cursor_factory=RealDictCursor)
        return conn
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def ph():
    return "%s" if is_postgres() else "?"

def hash_password(password):
    return hashlib.sha256(str.encode(password)).hexdigest()
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    id_type = "SERIAL PRIMARY KEY" if is_postgres() else "INTEGER PRIMARY KEY AUTOINCREMENT"

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS users (
        id {id_type},
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL
    )
    """)

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS contracts (
        id {id_type},
        il_ilce TEXT,
        mahalle TEXT,
        cadde_sokak TEXT,
        numara TEXT,
        cinsi TEXT,
        kiraya_veren_ad TEXT,
        kiraya_veren_tc TEXT,
        kiraya_veren_adres TEXT,
        kiraci_ad TEXT,
        kiraci_tc TEXT,
        kiraci_adres TEXT,
        kiraci_is_adres TEXT,
        baslangic_tarihi TEXT,
        bitis_tarihi TEXT,
        akdin_suresi TEXT,
        aylik_kira TEXT,
        yillik_kira TEXT,
        odeme_sekli TEXT,
        kullanim_amaci TEXT,
        simdiki_durumu TEXT,
        demirbaslar TEXT,
        dogalgaz_no TEXT,
        elektrik_no TEXT,
        su_no TEXT,
        dask_no TEXT,
        apartman_sifresi TEXT,
        kefil_bilgisi TEXT,
        ekleyen_kullanici TEXT,
        kayit_tarihi TEXT
    )
    """)

    cursor.execute(f"SELECT * FROM users WHERE username = {ph()}", ("admin",))
    if not cursor.fetchone():
        cursor.execute(
            f"INSERT INTO users (username, password, full_name, role) VALUES ({ph()}, {ph()}, {ph()}, {ph()})",
            ("admin", hash_password("1234"), "İşletme Yöneticisi", "admin")
        )

    conn.commit()
    conn.close()

def verify_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"SELECT * FROM users WHERE username = {ph()} AND password = {ph()}",
        (username, hash_password(password))
    )
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def add_user(username, password, full_name, role):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"INSERT INTO users (username, password, full_name, role) VALUES ({ph()}, {ph()}, {ph()}, {ph()})",
            (username, hash_password(password), full_name, role)
        )
        conn.commit()
        return True, "Kullanıcı başarıyla eklendi."
    except Exception:
        conn.rollback()
        return False, "Bu kullanıcı adı zaten mevcut!"
    finally:
        conn.close()

def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role FROM users")
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"DELETE FROM users WHERE id = {ph()} AND username != 'admin'", (user_id,))
    conn.commit()
    conn.close()

def add_contract(data):
    conn = get_connection()
    cursor = conn.cursor()
    data["kayit_tarihi"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    columns = ", ".join(data.keys())
    placeholders = ", ".join([ph()] * len(data))
    sql = f"INSERT INTO contracts ({columns}) VALUES ({placeholders})"
    
    cursor.execute(sql, list(data.values()))
    conn.commit()
    conn.close()

def get_all_contracts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contracts ORDER BY id DESC")
    contracts = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return contracts

def delete_contract(contract_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"DELETE FROM contracts WHERE id = {ph()}", (contract_id,))
    conn.commit()
    conn.close()
