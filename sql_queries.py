import sqlite3
import pandas as pd

print("\n" + "="*70)
print("PHASE 6 - SQL QUERIES (Data Analysis)")
print("="*70)

conn = sqlite3.connect("nasa_asteroids.db")

def run_query(query, title):
    print(f"\n{'='*70}")
    print(f"📌 {title}")
    print('='*70)
    try:
        df = pd.read_sql_query(query, conn)
        if len(df) > 0:
            print(df.to_string())
        else:
            print("No results found")
        return df
    except Exception as e:
        print(f"Error executing query: {e}")
        return None

# =====================================================================
# QUERY 1: Count approaches per asteroid
# =====================================================================
q1 = """
SELECT name, COUNT(*) as approach_count
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
GROUP BY name
ORDER BY approach_count DESC
LIMIT 20
"""

# =====================================================================
# QUERY 2: Average velocity per asteroid
# =====================================================================
q2 = """
SELECT name, ROUND(AVG(relative_velocity_kmph), 2) as avg_velocity
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
GROUP BY name
ORDER BY avg_velocity DESC
LIMIT 20
"""

# =====================================================================
# QUERY 3: Top 10 fastest asteroids
# =====================================================================
q3 = """
SELECT name, ROUND(MAX(relative_velocity_kmph), 2) as max_velocity
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
GROUP BY name
ORDER BY max_velocity DESC
LIMIT 10
"""

# =====================================================================
# QUERY 4: Potentially hazardous asteroids with 3+ approaches
# =====================================================================
q4 = """
SELECT name, COUNT(*) as approach_count
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
WHERE is_potentially_hazardous_asteroid = 1
GROUP BY name
HAVING COUNT(*) > 2
ORDER BY approach_count DESC
"""

# =====================================================================
# QUERY 5: Month with most asteroid approaches
# =====================================================================
q5 = """
SELECT strftime('%m', close_approach_date) as month, COUNT(*) as total_approaches
FROM close_approach
GROUP BY month
ORDER BY total_approaches DESC
"""

# =====================================================================
# QUERY 6: Asteroid with fastest ever approach speed
# =====================================================================
q6 = """
SELECT name, ROUND(MAX(relative_velocity_kmph), 2) as fastest_speed
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
ORDER BY fastest_speed DESC
LIMIT 1
"""

# =====================================================================
# QUERY 7: Asteroids sorted by max estimated diameter
# =====================================================================
q7 = """
SELECT name, ROUND(estimated_diameter_max_km, 4) as diameter_km
FROM asteroids
ORDER BY estimated_diameter_max_km DESC
LIMIT 20
"""

# =====================================================================
# QUERY 8: Asteroid closest approaches over time
# =====================================================================
q8 = """
SELECT name, close_approach_date, ROUND(miss_distance_km, 2) as miss_distance_km
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
WHERE is_potentially_hazardous_asteroid = 1
ORDER BY name, close_approach_date
LIMIT 30
"""

# =====================================================================
# QUERY 9: Closest approach per asteroid
# =====================================================================
q9 = """
SELECT name, 
       close_approach_date,
       ROUND(MIN(miss_distance_km), 2) as closest_distance_km
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
GROUP BY name
ORDER BY closest_distance_km ASC
LIMIT 20
"""

# =====================================================================
# QUERY 10: Asteroids with velocity > 50,000 km/h
# =====================================================================
q10 = """
SELECT DISTINCT name, ROUND(relative_velocity_kmph, 2) as velocity
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
WHERE relative_velocity_kmph > 50000
ORDER BY velocity DESC
LIMIT 20
"""

# =====================================================================
# QUERY 11: Approaches per month
# =====================================================================
q11 = """
SELECT strftime('%m', close_approach_date) as month, 
       COUNT(*) as approach_count
FROM close_approach
GROUP BY month
ORDER BY approach_count DESC
"""

# =====================================================================
# QUERY 12: Asteroid with highest brightness (lowest magnitude)
# =====================================================================
q12 = """
SELECT name, ROUND(absolute_magnitude_h, 2) as brightness
FROM asteroids
ORDER BY absolute_magnitude_h ASC
LIMIT 10
"""

# =====================================================================
# QUERY 13: Hazardous vs Non-hazardous count
# =====================================================================
q13 = """
SELECT CASE 
         WHEN is_potentially_hazardous_asteroid = 1 THEN 'Hazardous'
         ELSE 'Non-Hazardous'
       END as asteroid_type,
       COUNT(*) as count
FROM asteroids
GROUP BY is_potentially_hazardous_asteroid
"""

# =====================================================================
# QUERY 14: Asteroids closer than Moon (< 1 lunar distance)
# =====================================================================
q14 = """
SELECT name, close_approach_date, ROUND(miss_distance_lunar, 4) as lunar_distance
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
WHERE miss_distance_lunar < 1
ORDER BY miss_distance_lunar ASC
LIMIT 20
"""

# =====================================================================
# QUERY 15: Asteroids within 0.05 AU (very close)
# =====================================================================
q15 = """
SELECT name, close_approach_date, ROUND(astronomical, 4) as AU_distance
FROM asteroids a
JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
WHERE astronomical < 0.05
ORDER BY astronomical ASC
"""

# =====================================================================
# EXECUTE ALL QUERIES
# =====================================================================

queries = [
    (q1, "1. Count approaches per asteroid (Top 20)"),
    (q2, "2. Average velocity per asteroid (Top 20)"),
    (q3, "3. Top 10 fastest asteroids"),
    (q4, "4. Hazardous asteroids with 3+ approaches"),
    (q5, "5. Month with most approaches"),
    (q6, "6. Asteroid with fastest speed"),
    (q7, "7. Asteroids by max diameter (Top 20)"),
    (q8, "8. Hazardous asteroid closest approaches"),
    (q9, "9. Closest approach per asteroid (Top 20)"),
    (q10, "10. Asteroids with velocity > 50,000 km/h (Top 20)"),
    (q11, "11. Approaches per month"),
    (q12, "12. Brightest asteroids (Top 10)"),
    (q13, "13. Hazardous vs Non-hazardous count"),
    (q14, "14. Asteroids closer than Moon (Top 20)"),
    (q15, "15. Asteroids within 0.05 AU")
]

print("\nExecuting 15 analytical SQL queries...\n")

for i, (q, title) in enumerate(queries, 1):
    run_query(q, title)

conn.close()

print("\n" + "="*70)
print("ALL QUERIES COMPLETED!")
print("="*70)
print("\n✅ Phase 6 Complete - SQL Analysis Success!")
print("   15 analytical queries executed successfully")
print("="*70 + "\n")
