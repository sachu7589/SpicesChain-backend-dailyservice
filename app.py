from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from datetime import datetime
from typing import List, Optional
import os
from dotenv import load_dotenv
from models import SpicePrice, SpicePriceCreate
from database import get_database
from scraper import get_today_cardamom_price
from scheduler import scheduler_instance
import uvicorn

load_dotenv()

app = FastAPI(title="Spices Chain API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Spices Chain API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.post("/scrape-cardamom", response_model=List[SpicePrice])
async def scrape_cardamom_prices(db=Depends(get_database)):
    """Scrape today's cardamom prices and store in database"""
    try:
        # Check if today's data already exists
        today = datetime.now().strftime('%Y-%m-%d')
        existing_today = db.spice_prices.find_one({
            "spice_name": "Cardamom",
            "date_time": {"$regex": f"^{today}"}
        })
        
        if existing_today:
            return {"message": f"Today's price data already exists for {today}. No new data inserted."}
        
        # Get scraped data
        scraped_data = get_today_cardamom_price()
        
        if not scraped_data:
            raise HTTPException(status_code=404, detail="No cardamom price data found")
        
        # Convert to our schema and insert - combine min and max into single document
        if scraped_data:
            # Parse the date from first item
            first_item = scraped_data[0]
            if first_item['date']:
                try:
                    # Try to parse the date format from the website
                    parsed_date = datetime.strptime(first_item['date'], '%d-%m-%Y')
                    date_time_str = parsed_date.isoformat()
                except ValueError:
                    # If parsing fails, use current date
                    date_time_str = datetime.utcnow().isoformat()
            else:
                date_time_str = datetime.utcnow().isoformat()
            
            # Calculate min and max amounts from all records
            amounts = []
            for item in scraped_data:
                if item['avg_price']:
                    try:
                        amount = float(item['avg_price'].replace(',', ''))
                        amounts.append(amount)
                    except (ValueError, TypeError):
                        continue
            
            if amounts:
                min_amount = min(amounts)
                max_amount = max(amounts)
                avg_amount = sum(amounts) / len(amounts)
                
                # Create single document with min, max, and average
                spice_price_data = {
                    "spice_name": "Cardamom",
                    "min_amount": min_amount,
                    "max_amount": max_amount,
                    "avg_amount": avg_amount,
                    "date_time": date_time_str,
                    "total_records": len(amounts)
                }
                
                # Check if record already exists for this specific date
                existing = db.spice_prices.find_one({
                    "spice_name": "Cardamom",
                    "date_time": date_time_str
                })
                
                if not existing:
                    # Insert into database
                    result = db.spice_prices.insert_one(spice_price_data)
                    spice_price_data['_id'] = str(result.inserted_id)
                    return [spice_price_data]
                else:
                    return {"message": f"Price record already exists for {date_time_str}"}
            else:
                raise HTTPException(status_code=404, detail="No valid amounts found in scraped data")
        else:
            raise HTTPException(status_code=404, detail="No scraped data available")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")

@app.post("/check-and-scrape-today")
async def check_and_scrape_today(db=Depends(get_database)):
    """Check if today's price exists, if not scrape and insert"""
    try:
        # Check if today's data already exists
        today = datetime.now().strftime('%Y-%m-%d')
        existing_today = db.spice_prices.find_one({
            "spice_name": "Cardamom",
            "date_time": {"$regex": f"^{today}"}
        })
        
        if existing_today:
            return {
                "message": f"Today's price data already exists for {today}",
                "existing_data": {
                    "spice_name": existing_today["spice_name"],
                    "min_amount": existing_today["min_amount"],
                    "max_amount": existing_today["max_amount"],
                    "avg_amount": existing_today["avg_amount"],
                    "date_time": existing_today["date_time"],
                    "total_records": existing_today["total_records"]
                }
            }
        
        # If not exists, trigger scraping
        from scheduler import scheduler_instance
        await scheduler_instance.scrape_and_store_prices()
        
        # Check again after scraping
        updated_today = db.spice_prices.find_one({
            "spice_name": "Cardamom",
            "date_time": {"$regex": f"^{today}"}
        })
        
        if updated_today:
            return {
                "message": f"Successfully scraped and inserted today's data for {today}",
                "new_data": {
                    "spice_name": updated_today["spice_name"],
                    "min_amount": updated_today["min_amount"],
                    "max_amount": updated_today["max_amount"],
                    "avg_amount": updated_today["avg_amount"],
                    "date_time": updated_today["date_time"],
                    "total_records": updated_today["total_records"]
                }
            }
        else:
            return {"message": "Scraping completed but no data was inserted"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Check and scrape failed: {str(e)}")

@app.get("/startup-check")
async def startup_check(db=Depends(get_database)):
    """Check if today's data exists and show startup status"""
    try:
        today = datetime.now().strftime('%Y-%m-%d')
        existing_today = db.spice_prices.find_one({
            "spice_name": "Cardamom",
            "date_time": {"$regex": f"^{today}"}
        })
        
        if existing_today:
            return {
                "status": "data_exists",
                "message": f"Today's data exists for {today}",
                "data": {
                    "spice_name": existing_today["spice_name"],
                    "min_amount": existing_today["min_amount"],
                    "max_amount": existing_today["max_amount"],
                    "avg_amount": existing_today["avg_amount"],
                    "date_time": existing_today["date_time"],
                    "total_records": existing_today["total_records"]
                }
            }
        else:
            return {
                "status": "no_data",
                "message": f"No data found for today ({today})",
                "suggestion": "Use POST /check-and-scrape-today to fetch today's data"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Startup check failed: {str(e)}")

@app.get("/spice-prices", response_model=List[SpicePrice])
async def get_spice_prices(
    spice_name: Optional[str] = None,
    limit: int = 100,
    db=Depends(get_database)
):
    """Get spice prices with optional filtering"""
    query = {}
    if spice_name:
        query["spice_name"] = spice_name
    
    cursor = db.spice_prices.find(query).sort("date_time", -1).limit(limit)
    prices = []
    for doc in cursor:
        doc['_id'] = str(doc['_id'])
        prices.append(doc)
    
    return prices

@app.get("/spice-prices/all", response_model=List[SpicePrice])
async def get_all_spice_prices(
    spice_name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db=Depends(get_database)
):
    """Get all spice prices with optional filtering by spice name and date range"""
    query = {}
    
    if spice_name:
        query["spice_name"] = spice_name
    
    if start_date or end_date:
        date_query = {}
        if start_date:
            date_query["$gte"] = start_date
        if end_date:
            date_query["$lte"] = end_date
        query["date_time"] = date_query
    
    cursor = db.spice_prices.find(query).sort("date_time", -1)
    prices = []
    for doc in cursor:
        doc['_id'] = str(doc['_id'])
        prices.append(doc)
    
    return prices

@app.get("/spice-prices/stats")
async def get_spice_price_stats(db=Depends(get_database)):
    """Get statistics about spice prices"""
    total_records = db.spice_prices.count_documents({})
    
    # Get unique spice names
    spice_names = db.spice_prices.distinct("spice_name")
    
    # Get latest prices for each spice
    latest_prices = []
    for spice in spice_names:
        latest = db.spice_prices.find_one(
            {"spice_name": spice},
            sort=[("date_time", -1)]
        )
        if latest:
            latest['_id'] = str(latest['_id'])
            latest_prices.append(latest)
    
    # Get price range for each spice
    price_stats = []
    for spice in spice_names:
        pipeline = [
            {"$match": {"spice_name": spice}},
            {"$group": {
                "_id": "$spice_name",
                "min_price": {"$min": "$amount"},
                "max_price": {"$max": "$amount"},
                "avg_price": {"$avg": "$amount"},
                "count": {"$sum": 1}
            }}
        ]
        stats = list(db.spice_prices.aggregate(pipeline))
        if stats:
            price_stats.append(stats[0])
    
    return {
        "total_records": total_records,
        "spice_names": spice_names,
        "latest_prices": latest_prices,
        "price_statistics": price_stats
    }

@app.get("/spice-prices/{spice_name}", response_model=List[SpicePrice])
async def get_spice_prices_by_name(
    spice_name: str,
    limit: int = 100,
    db=Depends(get_database)
):
    """Get prices for a specific spice"""
    cursor = db.spice_prices.find({"spice_name": spice_name}).sort("date_time", -1).limit(limit)
    prices = []
    for doc in cursor:
        doc['_id'] = str(doc['_id'])
        prices.append(doc)
    
    return prices

@app.get("/spice-prices/latest/{spice_name}", response_model=SpicePrice)
async def get_latest_spice_price(
    spice_name: str,
    db=Depends(get_database)
):
    """Get the latest price for a specific spice"""
    doc = db.spice_prices.find_one(
        {"spice_name": spice_name},
        sort=[("date_time", -1)]
    )
    
    if not doc:
        raise HTTPException(status_code=404, detail=f"No prices found for {spice_name}")
    
    doc['_id'] = str(doc['_id'])
    return doc

@app.delete("/spice-prices/{price_id}")
async def delete_spice_price(price_id: str, db=Depends(get_database)):
    """Delete a specific spice price record"""
    from bson import ObjectId
    
    try:
        result = db.spice_prices.delete_one({"_id": ObjectId(price_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Price record not found")
        return {"message": "Price record deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid price ID: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """Start the scheduler when the app starts and check today's data"""
    # Start the scheduler
    scheduler_instance.start_scheduler()
    
    # Check if today's data exists, if not insert it
    try:
        from database import get_database
        db = get_database()
        
        # Check if today's data already exists
        today = datetime.now().strftime('%Y-%m-%d')
        existing_today = db.spice_prices.find_one({
            "spice_name": "Cardamom",
            "date_time": {"$regex": f"^{today}"}
        })
        
        if not existing_today:
            print(f"Today's data not found for {today}. Running initial scrape...")
            await scheduler_instance.scrape_and_store_prices()
        else:
            print(f"Today's data already exists for {today}. Skipping initial scrape.")
            
    except Exception as e:
        print(f"Error during startup data check: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Stop the scheduler when the app shuts down"""
    scheduler_instance.stop_scheduler()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)