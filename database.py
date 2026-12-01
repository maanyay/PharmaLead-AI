import sqlite3
from pathlib import Path

DATABASE_NAME = Path(__file__).resolve().parent / "pharmalead.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def add_missing_column(cursor, table, column, definition):
    columns = [
        row["name"]
        for row in cursor.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
    ]

    if column not in columns:
        cursor.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            organization TEXT NOT NULL,
            organization_type TEXT NOT NULL,
            location TEXT NOT NULL,
            product_interest TEXT NOT NULL,
            contact_person TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            purchase_intent TEXT NOT NULL,
            business_potential TEXT,
            engagement_level TEXT,
            score INTEGER DEFAULT 0,
            priority TEXT DEFAULT 'Pending'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS representatives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            region TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id INTEGER,
            representative_id INTEGER,
            assigned_date TEXT,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (lead_id) REFERENCES leads(id),
            FOREIGN KEY (representative_id)
                REFERENCES representatives(id)
        )
    """)

    # Update existing databases without deleting records
    add_missing_column(
        cursor, "leads", "business_potential", "TEXT"
    )

    add_missing_column(
        cursor, "leads", "engagement_level", "TEXT"
    )

    add_missing_column(
        cursor, "assignments", "assigned_date", "TEXT"
    )

    # Database indexes
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_leads_organization
        ON leads(organization)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_leads_priority
        ON leads(priority)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assignments_lead
        ON assignments(lead_id)
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("PharmaLead AI database updated successfully!")