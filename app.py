import sqlite3
import pandas as pd
import streamlit as st

st.set_page_config(page_title="NASA NEO Dashboard", layout="wide")
st.write("Analyze asteroid close approaches, velocity, distance, and hazard level using real NASA data.")

# Shared connection
conn = sqlite3.connect("nasa_asteroids.db", check_same_thread=False)


@st.cache_data(show_spinner=False)
def load_df(query: str, params=None):
    return pd.read_sql_query(query, conn, params=params or [])


@st.cache_data(show_spinner=False)
def load_ranges():
    mag_min, mag_max = load_df(
        "SELECT MIN(absolute_magnitude_h), MAX(absolute_magnitude_h) FROM asteroids"
    ).iloc[0]
    vel_min, vel_max = load_df(
        "SELECT MIN(relative_velocity_kmph), MAX(relative_velocity_kmph) FROM close_approach"
    ).iloc[0]
    dmin_min, dmin_max = load_df(
        "SELECT MIN(estimated_diameter_min_km), MAX(estimated_diameter_min_km) FROM asteroids"
    ).iloc[0]
    dmax_min, dmax_max = load_df(
        "SELECT MIN(estimated_diameter_max_km), MAX(estimated_diameter_max_km) FROM asteroids"
    ).iloc[0]
    au_min, au_max = load_df(
        "SELECT MIN(astronomical), MAX(astronomical) FROM close_approach"
    ).iloc[0]
    return {
        "mag": (float(mag_min or 0), float(mag_max or 30)),
        "vel": (float(vel_min or 0), float(vel_max or 200000)),
        "dmin": (float(dmin_min or 0), float(dmin_max or 5)),
        "dmax": (float(dmax_min or 0), float(dmax_max or 15)),
        "au": (float(au_min or 0), float(au_max or 0.2)),
    }


@st.cache_data(show_spinner=False)
def load_metrics():
    total_approaches = load_df("SELECT COUNT(*) AS c FROM close_approach").iloc[0]["c"]
    hazardous = load_df(
        "SELECT COUNT(*) AS c FROM asteroids WHERE is_potentially_hazardous_asteroid = 1"
    ).iloc[0]["c"]
    bright = load_df(
        "SELECT MIN(absolute_magnitude_h) AS m FROM asteroids"
    ).iloc[0]["m"]
    fastest = load_df(
        "SELECT MAX(relative_velocity_kmph) AS v FROM close_approach"
    ).iloc[0]["v"]
    return {
        "total_approaches": int(total_approaches or 0),
        "hazardous": int(hazardous or 0),
        "brightest_mag": float(bright or 0),
        "fastest": float(fastest or 0),
    }


queries = {
    "Count approaches per asteroid": """
        SELECT name, COUNT(*) AS approach_count
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        GROUP BY name
        ORDER BY approach_count DESC
    """,
    "Average velocity per asteroid": """
        SELECT name, AVG(relative_velocity_kmph) AS avg_velocity
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        GROUP BY name
        ORDER BY avg_velocity DESC
    """,
    "Top 10 fastest asteroids": """
        SELECT name, MAX(relative_velocity_kmph) AS max_velocity
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        GROUP BY name
        ORDER BY max_velocity DESC
        LIMIT 10
    """,
    "Hazardous asteroids > 3 approaches": """
        SELECT name, COUNT(*) AS approach_count
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        WHERE is_potentially_hazardous_asteroid = 1
        GROUP BY name
        HAVING approach_count > 3
    """,
    "Month with most approaches": """
        SELECT strftime('%m', close_approach_date) AS month, COUNT(*) AS total_approaches
        FROM close_approach
        GROUP BY month
        ORDER BY total_approaches DESC
    """,
    "Fastest ever asteroid": """
        SELECT name, MAX(relative_velocity_kmph) AS fastest_speed
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        ORDER BY fastest_speed DESC
        LIMIT 1
    """,
    "Sorted by max diameter": """
        SELECT name, estimated_diameter_max_km
        FROM asteroids
        ORDER BY estimated_diameter_max_km DESC
    """,
    "Velocity > 50,000 km/h": """
        SELECT DISTINCT name, relative_velocity_kmph
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        WHERE relative_velocity_kmph > 50000
    """,
    "Hazardous vs Non-hazardous count": """
        SELECT is_potentially_hazardous_asteroid, COUNT(*) AS count
        FROM asteroids
        GROUP BY is_potentially_hazardous_asteroid
    """,
    "Closer than Moon (<1 LD)": """
        SELECT name, close_approach_date, miss_distance_lunar
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        WHERE miss_distance_lunar < 1
        ORDER BY miss_distance_lunar ASC
    """,
    "Within 0.05 AU": """
        SELECT name, close_approach_date, astronomical
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        WHERE astronomical < 0.05
        ORDER BY astronomical ASC
    """,
}


def metric_cards():
    metrics = load_metrics()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Close Approaches", f"{metrics['total_approaches']:,}")
    c2.metric("Hazardous Asteroids", f"{metrics['hazardous']:,}")
    c3.metric("Brightest Magnitude", f"{metrics['brightest_mag']:.2f}")
    c4.metric("Fastest Speed (km/h)", f"{metrics['fastest']:.0f}")


st.title("NASA Asteroid Tracker")
mode = st.sidebar.radio("Select", ["Approaches", "Queries"], index=0)
st.sidebar.header("Filter Criteria")

ranges = load_ranges()

if mode == "Approaches":
    metric_cards()

    mag_min, mag_max = st.sidebar.slider(
        "Min Magnitude",
        min_value=float(ranges["mag"][0]),
        max_value=float(ranges["mag"][1]),
        value=(float(ranges["mag"][0]), float(ranges["mag"][1])),
    )

    vel_min, vel_max = st.sidebar.slider(
        "Relative_velocity_kmph Range",
        min_value=float(ranges["vel"][0]),
        max_value=float(ranges["vel"][1]),
        value=(float(ranges["vel"][0]), float(ranges["vel"][1])),
        step=100.0,
    )

    dmin, dmin_max = st.sidebar.slider(
        "Min Estimated Diameter (km)",
        min_value=float(ranges["dmin"][0]),
        max_value=float(ranges["dmin"][1]),
        value=(float(ranges["dmin"][0]), float(ranges["dmin"][1])),
    )

    dmax_min, dmax = st.sidebar.slider(
        "Max Estimated Diameter (km)",
        min_value=float(ranges["dmax"][0]),
        max_value=float(ranges["dmax"][1]),
        value=(float(ranges["dmax"][0]), float(ranges["dmax"][1])),
    )

    au_min, au_max = st.sidebar.slider(
        "Astronomical unit",
        min_value=float(ranges["au"][0]),
        max_value=float(ranges["au"][1]),
        value=(float(ranges["au"][0]), float(ranges["au"][1])),
    )

    hazardous_only = st.sidebar.checkbox("Only Show Potentially Hazardous", value=False)
    name_search = st.sidebar.text_input("Search", "")

    base_query = """
        SELECT a.name,
               a.absolute_magnitude_h,
               a.estimated_diameter_min_km,
               a.estimated_diameter_max_km,
               c.relative_velocity_kmph,
               c.astronomical,
               c.miss_distance_lunar,
               c.close_approach_date,
               a.is_potentially_hazardous_asteroid
        FROM asteroids a
        JOIN close_approach c ON a.neo_reference_id = c.neo_reference_id
        WHERE a.absolute_magnitude_h BETWEEN ? AND ?
          AND c.relative_velocity_kmph BETWEEN ? AND ?
          AND a.estimated_diameter_min_km >= ?
          AND a.estimated_diameter_max_km <= ?
          AND c.astronomical BETWEEN ? AND ?
    """

    params = [
        mag_min,
        mag_max,
        vel_min,
        vel_max,
        dmin,
        dmax,
        au_min,
        au_max,
    ]

    if hazardous_only:
        base_query += " AND a.is_potentially_hazardous_asteroid = 1"

    if name_search.strip():
        base_query += " AND a.name LIKE ?"
        params.append(f"%{name_search.strip()}%")

    base_query += " ORDER BY c.close_approach_date"

    df = load_df(base_query, params)

    st.subheader("Filtered Approaches")
    st.dataframe(df, width="stretch")

else:
    metric_cards()
    st.subheader("Predefined Queries")
    selected_query = st.selectbox("Choose a query", list(queries.keys()))
    df = load_df(queries[selected_query])
    st.dataframe(df, width="stretch")


st.sidebar.markdown("---")
st.sidebar.markdown("Run: streamlit run app.py")
