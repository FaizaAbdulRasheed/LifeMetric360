import sqlite3

def add_condition_column():
    db_path = "data/lifemetric.db"
    print(f"🔧 Connecting to {db_path}...")

    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    try:
        # Add the missing 'condition_label' column
        c.execute("ALTER TABLE skin_health ADD COLUMN condition_label TEXT DEFAULT 'Unknown'")
        print("✅ Successfully added 'condition_label' column.")
        conn.commit()
    except sqlite3.OperationalError as e:
        print(f"ℹ️ Note: {e}")

    conn.close()
    print("🎉 Database fixed! You can now run the app.")

if __name__ == "__main__":
    add_condition_column()