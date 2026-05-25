import sqlite3
import os

DB_PATH = 'healthcare.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DB_PATH):
        with open('schema.sql', 'r') as f:
            get_db().executescript(f.read())
