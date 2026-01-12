# NASA NEO Project

A web application for fetching, storing, and displaying data about Near-Earth Objects (NEOs) from NASA's API.

## Project Structure

```
nasa_neo_project/
├── data_fetch.py          # Script to fetch NEO data from NASA API
├── app.py                 # Flask web application
├── database.db            # SQLite database (created after first data fetch)
├── requirements.txt       # Python dependencies
├── templates/
│   ├── index.html        # Main dashboard page
│   └── neo_detail.html   # Individual NEO detail page
└── README.md             # This file
```

## Features

- **Data Fetching**: Automatically fetches Near-Earth Object data from NASA's NEO API
- **Database Storage**: Stores NEO information and close approach data in SQLite
- **Web Dashboard**: Interactive web interface to browse and filter NEOs
- **Statistics**: Real-time statistics about stored NEOs
- **Filtering**: Filter NEOs by hazard status and search by name
- **Detail Pages**: View detailed information about each NEO including close approach events
- **REST API**: API endpoints for programmatic access to data

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get NASA API Key

1. Go to [NASA API Portal](https://api.nasa.gov/)
2. Sign up for a free account
3. Get your API key for the "Asteroids - NeoWs" API
4. Update the `NASA_API_KEY` in `data_fetch.py` with your key

### 3. Fetch Initial Data

Run the data fetching script to populate the database:

```bash
python data_fetch.py
```

This will:

- Fetch NEO data for the next 7 days
- Create the SQLite database with required tables
- Store NEO and close approach data

### 4. Start the Web Application

```bash
python app.py
```

The application will be available at: `http://localhost:5000`

## API Endpoints

### Get All NEOs

```
GET /api/neos?hazardous_only=false&sort_by=created_at
```

Query Parameters:

- `hazardous_only`: Filter potentially hazardous objects (true/false)
- `sort_by`: Sort field (default: created_at)

### Get Statistics

```
GET /api/statistics
```

Returns:

- Total NEOs count
- Potentially hazardous NEOs count
- Average diameter
- Total close approach events

### Health Check

```
GET /health
```

## Database Schema

### neo Table

- `id`: Primary key
- `neo_id`: NASA NEO reference ID
- `name`: NEO name
- `nasa_jpl_url`: Link to NASA JPL page
- `estimated_diameter_min`: Minimum estimated diameter (km)
- `estimated_diameter_max`: Maximum estimated diameter (km)
- `is_potentially_hazardous`: Boolean flag
- `created_at`: Timestamp

### close_approach Table

- `id`: Primary key
- `neo_id`: Reference to NEO
- `close_approach_date`: Date of close approach
- `relative_velocity`: Velocity in km/s
- `miss_distance`: Distance of closest approach in km
- `orbiting_body`: Body being orbited (usually Earth)

## Usage Examples

### Fetch data for 14 days

```python
from data_fetch import fetch_neo_data, store_neo_data_in_db

data = fetch_neo_data(days=14)
store_neo_data_in_db(data)
```

### Get hazardous NEOs via API

```bash
curl "http://localhost:5000/api/neos?hazardous_only=true"
```

### Check application health

```bash
curl "http://localhost:5000/health"
```

## Features Explained

### Dashboard

- View all stored NEOs
- See real-time statistics
- Filter by hazard status
- Search NEOs by name

### NEO Details Page

- View complete NEO information
- See all close approach events with dates and velocities
- Link to NASA JPL official page

### Real-Time Updates

Statistics update dynamically based on filtered results.

## Configuration

To customize the application:

1. **Change API fetch period**: Edit the `days` parameter in `data_fetch.py`
2. **Modify database location**: Change `DB_PATH` in `app.py`
3. **Update web interface**: Edit templates in the `templates/` folder
4. **Change API key**: Update `NASA_API_KEY` in `data_fetch.py`

## Troubleshooting

### Database not found error

Run `python data_fetch.py` first to create the database.

### API key error

Ensure you've set `NASA_API_KEY` to your actual NASA API key from api.nasa.gov

### Port already in use

Change the port in `app.py`: `app.run(port=5001)`

### No data displayed

Check that `database.db` exists and contains data by running `data_fetch.py`

## Requirements

- Python 3.7+
- Flask 2.3.3
- requests 2.31.0
- Modern web browser for the dashboard

## Future Enhancements

- Add data export functionality (CSV, JSON)
- Implement scheduled automatic data updates
- Add orbital prediction visualizations
- User authentication for bookmarking NEOs
- Email alerts for close approaches
- Integration with other space APIs

## License

This project is for educational purposes and uses NASA's public API.

## References

- [NASA NEO API Documentation](https://api.nasa.gov/#NeoWS)
- [NASA Planetary Defense](https://www.nasa.gov/planetary-defense/nasa-s-planetary-defense-mission/)
