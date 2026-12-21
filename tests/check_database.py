import sqlite3

db = sqlite3.connect("data/lupus_guard.db")

print("DATABASE CONNECTED")

query = "SELECT name FROM sqlite_master WHERE type = ?"
tables = db.execute(query, ("table",)).fetchall()

print("\nDATABASE TABLES:")
for table in tables:
    print("-", table[0])

db.close()