import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import logging
from database import get_database
from scraper import get_today_cardamom_price
from models import SpicePriceCreate

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SpicePriceScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.db = get_database()
    
    async def scrape_and_store_prices(self):
        """Scrape cardamom prices and store in database"""
        try:
            logger.info("Starting daily spice price scraping...")
            
            # Check if today's data already exists
            today = datetime.now().strftime('%Y-%m-%d')
            existing_today = self.db.spice_prices.find_one({
                "spice_name": "Cardamom",
                "date_time": {"$regex": f"^{today}"}
            })
            
            if existing_today:
                logger.info(f"Today's price data already exists for {today}. Skipping scraping.")
                return
            
            # Get scraped data
            scraped_data = get_today_cardamom_price()
            
            if not scraped_data:
                logger.warning("No cardamom price data found")
                return
            
            # Convert to our schema and insert - combine min and max into single document
            inserted_count = 0
            if scraped_data:
                try:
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
                        existing = self.db.spice_prices.find_one({
                            "spice_name": "Cardamom",
                            "date_time": date_time_str
                        })
                        
                        if not existing:
                            # Insert into database
                            result = self.db.spice_prices.insert_one(spice_price_data)
                            inserted_count += 1
                            logger.info(f"Inserted new price record: Cardamom - Min: {min_amount}, Max: {max_amount}, Avg: {avg_amount} for {date_time_str}")
                        else:
                            logger.info(f"Price record already exists for {date_time_str}")
                    else:
                        logger.warning("No valid amounts found in scraped data")
                        
                except Exception as e:
                    logger.error(f"Error processing price records: {e}")
            
            if inserted_count > 0:
                logger.info(f"Daily scraping completed. Inserted {inserted_count} new records.")
            else:
                logger.info("Daily scraping completed. No new records inserted.")
            
        except Exception as e:
            logger.error(f"Error in daily scraping: {e}")
    
    def start_scheduler(self):
        """Start the scheduler with daily execution at 9 AM"""
        # Schedule to run daily at 9:00 AM
        self.scheduler.add_job(
            self.scrape_and_store_prices,
            trigger=CronTrigger(hour=9, minute=0),
            id='daily_spice_scraping',
            name='Daily Spice Price Scraping',
            replace_existing=True
        )
        
        # Also add a job to run every 6 hours for more frequent updates
        self.scheduler.add_job(
            self.scrape_and_store_prices,
            trigger=CronTrigger(hour='*/6'),
            id='frequent_spice_scraping',
            name='Frequent Spice Price Scraping',
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info("Scheduler started - Daily scraping at 9:00 AM and every 6 hours")
    
    def stop_scheduler(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

# Global scheduler instance
scheduler_instance = SpicePriceScheduler()
