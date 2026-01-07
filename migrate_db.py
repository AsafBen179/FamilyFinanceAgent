"""Database migration script - adds new columns for financial features."""
import sqlite3
import os

DB_PATH = "./data/family_finance.db"


def migrate():
    if not os.path.exists(DB_PATH):
        print("Database not found. Will be created on first run.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check and add columns to expenses table
    cursor.execute("PRAGMA table_info(expenses)")
    columns = [col[1] for col in cursor.fetchall()]

    if "is_fixed" not in columns:
        print("Adding is_fixed column to expenses...")
        cursor.execute("ALTER TABLE expenses ADD COLUMN is_fixed BOOLEAN DEFAULT 0")

    if "is_recurring" not in columns:
        print("Adding is_recurring column to expenses...")
        cursor.execute("ALTER TABLE expenses ADD COLUMN is_recurring BOOLEAN DEFAULT 0")

    if "recurring_id" not in columns:
        print("Adding recurring_id column to expenses...")
        cursor.execute("ALTER TABLE expenses ADD COLUMN recurring_id INTEGER")

    # Create incomes table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incomes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id VARCHAR NOT NULL,
            user_id VARCHAR NOT NULL,
            amount FLOAT NOT NULL,
            currency VARCHAR DEFAULT 'ILS',
            source VARCHAR,
            description VARCHAR,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            is_fixed BOOLEAN DEFAULT 1
        )
    """)
    print("Incomes table ready.")

    # Create budgets table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            limit_amount FLOAT NOT NULL,
            currency VARCHAR DEFAULT 'ILS',
            period VARCHAR DEFAULT 'monthly'
        )
    """)
    print("Budgets table ready.")

    # Create recurring_expenses table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recurring_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id VARCHAR NOT NULL,
            description VARCHAR NOT NULL,
            amount FLOAT NOT NULL,
            currency VARCHAR DEFAULT 'ILS',
            category VARCHAR,
            frequency VARCHAR DEFAULT 'monthly',
            day_of_month INTEGER,
            is_active BOOLEAN DEFAULT 1
        )
    """)
    print("Recurring expenses table ready.")

    conn.commit()
    conn.close()
    print("Migration complete!")


if __name__ == "__main__":
    migrate()
