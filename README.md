# Spices Chain API

A FastAPI-based REST API for managing spice prices with web scraping and MongoDB storage.

## Features

- FastAPI with automatic API documentation
- MongoDB integration for data storage
- Web scraping for cardamom prices
- CORS support
- CRUD operations for spice prices
- Real-time price fetching

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set environment variables:
```bash
export MONGODB_URL="mongodb+srv://spiceschain:12345@cluster0.0lbyq9u.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
```

3. Run the application:
```bash
python app.py
```

Or with uvicorn:
```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

## API Endpoints

- `GET /` - Welcome message
- `GET /health` - Health check
- `GET /startup-check` - Check if today's data exists and show startup status
- `POST /scrape-cardamom` - Scrape and store cardamom prices (checks if today's data exists)
- `POST /check-and-scrape-today` - Check if today's price exists, if not scrape and insert
- `GET /spice-prices` - Get spice prices with optional filtering (limit 100)
- `GET /spice-prices/all` - Get ALL spice prices with date range filtering
- `GET /spice-prices/stats` - Get statistics about spice prices
- `GET /spice-prices/{spice_name}` - Get prices for specific spice
- `GET /spice-prices/latest/{spice_name}` - Get latest price for spice
- `DELETE /spice-prices/{price_id}` - Delete specific price record

## Automatic Scheduling

The scraper runs automatically:
- **Daily at 9:00 AM** - Main daily scraping
- **Every 6 hours** - Frequent updates for more current data

No manual intervention needed - the scheduler starts when the app starts and stops when it shuts down.

## API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

## Database Schema

**Database**: `test`  
**Collection**: `spice_prices`

```json
{
  "spice_name": "Cardamom",
  "min_amount": 1200.50,
  "max_amount": 1300.75,
  "avg_amount": 1250.50,
  "date_time": "2024-01-15T10:30:00",
  "total_records": 5
}
```

**Fields:**
- `spice_name`: Name of the spice
- `min_amount`: Minimum price from all records for the day
- `max_amount`: Maximum price from all records for the day  
- `avg_amount`: Average price from all records for the day
- `date_time`: Date and time of the price data
- `total_records`: Number of individual records processed for this day

## Environment Variables

- `MONGODB_URL` - MongoDB connection string

## Development

The application runs on `http://localhost:8000` by default.
