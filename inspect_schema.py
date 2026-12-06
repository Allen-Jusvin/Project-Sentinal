
import sqlite3

connection = sqlite3.connect("sentinel.db")

tables = connection.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""").fetchall()

for table in tables:
    table_name = table[0]

    print("\n" + "=" * 60)
    print("TABLE:", table_name)
    print("=" * 60)

    columns = connection.execute(
        f'PRAGMA table_info("{table_name}")'
    ).fetchall()

    for column in columns:
        print(column)

connection.close()
