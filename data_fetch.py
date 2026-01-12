import requests
from datetime import datetime, timedelta
import sqlite3
import os
import time

API_KEY = "bU4wO0DgWOXLLl7V2jbrNcoLzkeJruiuJWzfhzvS"
BASE_URL = "https://api.nasa.gov/neo/rest/v1/feed"

# =====================================================================
# PHASE 4 - DATA CLEANING & COLLECTION
# =====================================================================

all_records = []
end_date = datetime.now().strftime("%Y-%m-%d")
start_date = (datetime.now() - timedelta(days=300)).strftime("%Y-%m-%d")  # 300 days for ~5000 records

current_date = datetime.strptime(start_date, "%Y-%m-%d")
end_datetime = datetime.strptime(end_date, "%Y-%m-%d")

print("\n" + "="*70)
print("PHASE 4 - DATA CLEANING & TRANSFORMATION")
print("="*70)

request_count = 0

while current_date <= end_datetime:
    fetch_end = min(current_date + timedelta(days=7), end_datetime)
    current_str = current_date.strftime("%Y-%m-%d")
    fetch_end_str = fetch_end.strftime("%Y-%m-%d")
    
    url = f"{BASE_URL}?start_date={current_str}&end_date={fetch_end_str}&api_key={API_KEY}"
    request_count += 1
    
    try:
        print(f"[Request {request_count}] Fetching {current_str} to {fetch_end_str}...", end=" ", flush=True)
        response = requests.get(url, timeout=15)
        
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            current_date = fetch_end + timedelta(days=1)
            continue
        
        data = response.json()
        neo_data = data['near_earth_objects']
        batch_count = 0
        
        for date in neo_data:
            asteroids = neo_data[date]
            for asteroid in asteroids:
                for approach in asteroid['close_approach_data']:
                    try:
                        record = {
                            "id": int(asteroid.get("id", 0)),
                            "neo_reference_id": int(asteroid.get("neo_reference_id", 0)),
                            "name": str(asteroid.get("name", "Unknown")).strip(),
                            "absolute_magnitude_h": float(asteroid.get("absolute_magnitude_h", 0.0)),
                            "estimated_diameter_min_km": float(
                                asteroid["estimated_diameter"]["kilometers"]["estimated_diameter_min"]
                            ),
                            "estimated_diameter_max_km": float(
                                asteroid["estimated_diameter"]["kilometers"]["estimated_diameter_max"]
                            ),
                            "is_potentially_hazardous_asteroid": int(
                                asteroid.get("is_potentially_hazardous_asteroid", False)
                            ),
                            "close_approach_date": datetime.strptime(
                                approach.get("close_approach_date", "2026-01-12"), "%Y-%m-%d"
                            ).date(),
                            "relative_velocity_kmph": float(
                                approach["relative_velocity"]["kilometers_per_hour"]
                            ),
                            "astronomical": float(
                                approach["miss_distance"]["astronomical"]
                            ),
                            "miss_distance_km": float(
                                approach["miss_distance"]["kilometers"]
                            ),
                            "miss_distance_lunar": float(
                                approach["miss_distance"]["lunar"]
                            ),
                            "orbiting_body": str(approach.get("orbiting_body", "Earth")).strip()
                        }
                        all_records.append(record)
                        batch_count += 1
                    except Exception as e:
                        pass
        
        print(f"OK ({batch_count} records) | Total: {len(all_records)}")
    except Exception as e:
        print(f"Error: {type(e).__name__}")
    
    current_date = fetch_end + timedelta(days=1)
    time.sleep(0.3)

print(f"\nCleaned records: {len(all_records)}")

# =====================================================================
# PHASE 5 - SQL DATABASE CREATION
# =====================================================================

print("\n" + "="*70)
print("PHASE 5 - SQL DATABASE CREATION & DATA INSERTION")
print("="*70)

# Create database path
db_path = os.path.join(os.path.dirname(__file__), "neo_data.db")

# Remove old database if exists
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"\n[DELETE] Old database removed")

# Connect to database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print(f"\n[CREATE] Connecting to database: {db_path}")

# =====================================================================
# TABLE 1: NEO (Near-Earth Objects)
# =====================================================================

print("\n[CREATE] Creating NEO table...")
cursor.execute("""
    CREATE TABLE neo (
        id INTEGER PRIMARY KEY,
        neo_reference_id INTEGER UNIQUE NOT NULL,
        name TEXT NOT NULL,
        absolute_magnitude_h REAL,
        estimated_diameter_min_km REAL NOT NULL,
        estimated_diameter_max_km REAL NOT NULL,
        is_potentially_hazardous INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

print("       NEO table created successfully")

# =====================================================================
# TABLE 2: CLOSE_APPROACH (Asteroid Approaches to Earth)
# =====================================================================

print("[CREATE] Creating CLOSE_APPROACH table...")
cursor.execute("""
    CREATE TABLE close_approach (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        neo_reference_id INTEGER NOT NULL,
        close_approach_date DATE NOT NULL,
        relative_velocity_kmph REAL NOT NULL,
        astronomical REAL,
        miss_distance_km REAL NOT NULL,
        miss_distance_lunar REAL,
        orbiting_body TEXT DEFAULT 'Earth',
        FOREIGN KEY (neo_reference_id) REFERENCES neo(neo_reference_id)
    )
""")

print("       CLOSE_APPROACH table created successfully")

# =====================================================================
# INSERT DATA
# =====================================================================

print("\n[INSERT] Inserting cleaned data into database...")

neo_inserted = 0
approach_inserted = 0
unique_neos = set()

for record in all_records:
    try:
        neo_ref_id = record["neo_reference_id"]
        
        # Only insert NEO once (unique)
        if neo_ref_id not in unique_neos:
            cursor.execute("""
                INSERT INTO neo 
                (neo_reference_id, name, absolute_magnitude_h, 
                 estimated_diameter_min_km, estimated_diameter_max_km, 
                 is_potentially_hazardous)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                neo_ref_id,
                record["name"],
                record["absolute_magnitude_h"],
                record["estimated_diameter_min_km"],
                record["estimated_diameter_max_km"],
                record["is_potentially_hazardous_asteroid"]
            ))
            unique_neos.add(neo_ref_id)
            neo_inserted += 1
        
        # Insert all close approach records
        cursor.execute("""
            INSERT INTO close_approach 
            (neo_reference_id, close_approach_date, relative_velocity_kmph, 
             astronomical, miss_distance_km, miss_distance_lunar, orbiting_body)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            neo_ref_id,
            str(record["close_approach_date"]),
            record["relative_velocity_kmph"],
            record["astronomical"],
            record["miss_distance_km"],
            record["miss_distance_lunar"],
            record["orbiting_body"]
        ))
        approach_inserted += 1
        
    except sqlite3.IntegrityError as e:
        # Skip duplicate NEO entries
        pass
    except Exception as e:
        print(f"Error inserting record: {e}")

conn.commit()

# =====================================================================
# VERIFY DATA
# =====================================================================

print("\n[VERIFY] Verifying database...")

cursor.execute("SELECT COUNT(*) FROM neo")
neo_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM close_approach")
approach_count = cursor.fetchone()[0]

print(f"\n       Unique NEOs: {neo_count}")
print(f"       Close Approaches: {approach_count}")

# Get summary statistics
cursor.execute("SELECT AVG(estimated_diameter_max_km) FROM neo")
avg_diameter = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM neo WHERE is_potentially_hazardous = 1")
hazardous_count = cursor.fetchone()[0]

print(f"\n[STATS] Database Statistics:")
print(f"       Average diameter: {avg_diameter:.4f} km")
print(f"       Potentially hazardous NEOs: {hazardous_count}")
print(f"       Non-hazardous NEOs: {neo_count - hazardous_count}")

# Show sample records
print(f"\n[SAMPLE] Sample NEO record:")
cursor.execute("SELECT * FROM neo LIMIT 1")
neo_sample = cursor.fetchone()
if neo_sample:
    print(f"       ID: {neo_sample[0]}")
    print(f"       Name: {neo_sample[2]}")
    print(f"       Diameter: {neo_sample[4]:.4f} - {neo_sample[5]:.4f} km")
    print(f"       Hazardous: {'Yes' if neo_sample[6] else 'No'}")

print(f"\n[SAMPLE] Sample close approach record:")
cursor.execute("SELECT * FROM close_approach LIMIT 1")
approach_sample = cursor.fetchone()
if approach_sample:
    print(f"       Date: {approach_sample[2]}")
    print(f"       Velocity: {approach_sample[3]:.2f} km/h")
    print(f"       Miss Distance: {approach_sample[5]:.2f} km")

conn.close()

print("\n" + "="*70)
print("DATABASE CREATION COMPLETE!")
print("="*70)
print(f"\nDatabase file: {db_path}")
print(f"Total NEOs: {neo_count}")
print(f"Total Approaches: {approach_count}")
print(f"\n✅ Phase 5 Complete - Ready for analysis!")
print("="*70)
