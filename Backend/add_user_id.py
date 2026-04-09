import sqlite3

# Path to your SQLite database
db_path = "instance/sickle_care.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Add user_id column with a default value of 0
    cursor.execute("ALTER TABLE Appointment ADD COLUMN user_id INTEGER DEFAULT 0")
    print("user_id column added successfully!")
except sqlite3.OperationalError as e:
    print(" Operation failed:", e)

conn.commit()
conn.close()