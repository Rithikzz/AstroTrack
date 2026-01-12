import sqlite3
import sys
import os

# Import the cleaned data from data_fetch
# First, run data_fetch to collect all_records
import requests
from datetime import datetime, timedelta
import time

API_KEY = "bU4wO0DgWOXLLl7V2jbrNcoLzkeJruiuJWzfhzvS"
BASE_URL = "https://api.nasa.gov/neo/rest/v1/feed"

print("\n" + "="*70)
print("COLLECTING DATA FROM NASA API...")
print("="*70)

all_records = []
end_date = datetime.now().strftime("%Y-%m-%d")
start_date = (datetime.now() - timedelta(days=300)).strftime("%Y-%m-%d")

current_date = datetime.strptime(start_date, "%Y-%m-%d")
end_datetime = datetime.strptime(end_date, "%Y-%m-%d")

request_count = 0

while current_date <= end_datetime:
    fetch_end = min(current_date + timedelta(days=7), end_datetime)
    current_str = current_date.strftime("%Y-%m-%d")
    fetch_end_str = fetch_end.strftime("%Y-%m-%d")
    
    url = f"{BASE_URL}?start_date={current_str}&end_date={fetch_end_str}&api_key={API_KEY}"
    request_count += 1
    
    try:
        print(f"[{request_count}] {current_str}...", end=" ", flush=True)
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
        
        print(f"OK ({batch_count})")
    except Exception as e:
        print(f"Error: {type(e).__name__}")
    
    current_date = fetch_end + timedelta(days=1)
    time.sleep(0.2)

print(f"\nTotal cleaned records collected: {len(all_records)}")

# =====================================================================
# DATABASE CREATION & INSERTION
# =====================================================================

print("\n" + "="*70)
print("DATABASE CREATION + TABLE CREATION + DATA INSERTION")
print("="*70)

# Connect to SQLite database (will auto-create file)
db_path = os.path.join(os.path.dirname(__file__), "nasa_asteroids.db")

# Remove old database if exists
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"\n[DELETE] Old database removed")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print(f"\n[CREATE] Database connected: {db_path}")

# =====================================================================
# Create Table 1: asteroids
# =====================================================================

print("[CREATE] Creating 'asteroids' table...")
cursor.execute("""
CREATE TABLE IF NOT EXISTS asteroids (
    id INTEGER PRIMARY KEY,
    neo_reference_id INTEGER UNIQUE NOT NULL,
    name TEXT NOT NULL,
    absolute_magnitude_h REAL,
    estimated_diameter_min_km REAL NOT NULL,
    estimated_diameter_max_km REAL NOT NULL,
    is_potentially_hazardous_asteroid INTEGER DEFAULT 0
)
""")
print("       ✅ Table 'asteroids' created")

# =====================================================================
# Create Table 2: close_approach
# =====================================================================

print("[CREATE] Creating 'close_approach' table...")
cursor.execute("""
CREATE TABLE IF NOT EXISTS close_approach (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    neo_reference_id INTEGER NOT NULL,
    close_approach_date DATE NOT NULL,
    relative_velocity_kmph REAL NOT NULL,
    astronomical REAL,
    miss_distance_km REAL NOT NULL,
    miss_distance_lunar REAL,
    orbiting_body TEXT DEFAULT 'Earth',
    FOREIGN KEY (neo_reference_id) REFERENCES asteroids(neo_reference_id)
)
""")
print("       ✅ Table 'close_approach' created")

# =====================================================================
# Insert Data
# =====================================================================

print("\n[INSERT] Inserting cleaned records into database...")

asteroid_insert_query = """
INSERT INTO asteroids (
    id, neo_reference_id, name, absolute_magnitude_h,
    estimated_diameter_min_km, estimated_diameter_max_km,
    is_potentially_hazardous_asteroid
) VALUES (?, ?, ?, ?, ?, ?, ?)
"""

approach_insert_query = """
INSERT INTO close_approach (
    neo_reference_id, close_approach_date,
    relative_velocity_kmph, astronomical,
    miss_distance_km, miss_distance_lunar,
    orbiting_body
) VALUES (?, ?, ?, ?, ?, ?, ?)
"""

inserted_asteroids = 0
inserted_approaches = 0
unique_asteroids = set()

for record in all_records:
    try:
        neo_ref_id = record["neo_reference_id"]
        
        # Insert asteroid only once (unique)
        if neo_ref_id not in unique_asteroids:
            cursor.execute(asteroid_insert_query, (
                record["id"],
                neo_ref_id,
                record["name"],
                record["absolute_magnitude_h"],
                record["estimated_diameter_min_km"],
                record["estimated_diameter_max_km"],
                record["is_potentially_hazardous_asteroid"]
            ))
            unique_asteroids.add(neo_ref_id)
            inserted_asteroids += 1
        
        # Insert all close approaches
        cursor.execute(approach_insert_query, (
            neo_ref_id,
            str(record["close_approach_date"]),
            record["relative_velocity_kmph"],
            record["astronomical"],
            record["miss_distance_km"],
            record["miss_distance_lunar"],
            record["orbiting_body"]
        ))
        inserted_approaches += 1
        
    except sqlite3.IntegrityError as e:
        # Skip duplicate asteroid entries
        pass
    except Exception as e:
        print(f"Error inserting record: {e}")

conn.commit()

print(f"       ✅ Inserted {inserted_asteroids} unique asteroids")
print(f"       ✅ Inserted {inserted_approaches} close approach records")

# =====================================================================
# Verify Database
# =====================================================================

print("\n[VERIFY] Verifying database integrity...")

cursor.execute("SELECT COUNT(*) FROM asteroids")
asteroid_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM close_approach")
approach_count = cursor.fetchone()[0]

print(f"\n       Total asteroids in DB: {asteroid_count}")
print(f"       Total approaches in DB: {approach_count}")

# Statistics
cursor.execute("SELECT AVG(estimated_diameter_max_km) FROM asteroids")
avg_diameter = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM asteroids WHERE is_potentially_hazardous_asteroid = 1")
hazardous_count = cursor.fetchone()[0]

print(f"\n[STATS] Database Statistics:")
print(f"       Average asteroid diameter: {avg_diameter:.4f} km")
print(f"       Potentially hazardous asteroids: {hazardous_count}")
print(f"       Safe asteroids: {asteroid_count - hazardous_count}")

# Show sample data
print(f"\n[SAMPLE] Sample asteroid record:")
cursor.execute("SELECT * FROM asteroids LIMIT 1")
sample_asteroid = cursor.fetchone()
if sample_asteroid:
    print(f"       ID: {sample_asteroid[0]}")
    print(f"       Name: {sample_asteroid[2]}")
    print(f"       Diameter: {sample_asteroid[4]:.4f} - {sample_asteroid[5]:.4f} km")
    print(f"       Hazardous: {'Yes' if sample_asteroid[6] else 'No'}")

print(f"\n[SAMPLE] Sample close approach record:")
cursor.execute("SELECT * FROM close_approach LIMIT 1")
sample_approach = cursor.fetchone()
if sample_approach:
    print(f"       Date: {sample_approach[2]}")
    print(f"       Velocity: {sample_approach[3]:.2f} km/h")
    print(f"       Miss Distance: {sample_approach[5]:.2f} km")

conn.close()

print("\n" + "="*70)
print("DATABASE SETUP COMPLETE!")
print("="*70)
print(f"\nDatabase file: {db_path}")
print(f"Total asteroids: {asteroid_count}")
print(f"Total close approaches: {approach_count}")
print(f"\n✅ Phase 5 Complete - Data Engineering Success!")
print("="*70)
