import sqlite3
import pandas as pd
import os

def check_integrity(db_file):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    tables = {
        'Locations': 'kill_tony_database/Locations.csv',
        'Venues': 'kill_tony_database/Venues.csv',
        'Persons': 'kill_tony_database/People.csv',
        'Episodes': 'kill_tony_database/Episodes.csv'
    }
    
    print(f"{'Table':<15} | {'DB Count':<10} | {'CSV Count':<10} | {'Status'}")
    print("-" * 55)
    
    for table, csv_path in tables.items():
        # Get DB count
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        db_count = cursor.fetchone()[0]
        
        # Get CSV count
        csv_count = 0
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            csv_count = len(df)
        
        status = "✓" if db_count == csv_count else "✗"
        print(f"{table:<15} | {db_count:<10} | {csv_count:<10} | {status}")
    
    conn.close()

if __name__ == "__main__":
    check_integrity('kill_tony.db')
