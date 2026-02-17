import sqlite3
import sys

def init_db(sql_file, db_file):
    try:
        conn = sqlite3.connect(db_file)
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql = f.read()
        conn.executescript(sql)
        conn.close()
        print(f"Successfully initialized {db_file} with {sql_file}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    init_db('kill_tony_complete.sql', 'kill_tony.db')
