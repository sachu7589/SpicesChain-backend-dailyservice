import requests
from bs4 import BeautifulSoup
from datetime import datetime
import sys

def get_today_cardamom_price():
    url = 'https://www.indianspices.com/marketing/price/domestic/daily-price.html'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
    }
    
    print("Connecting to website...")
    
    try:
        # Add timeout and verify SSL
        resp = requests.get(url, headers=headers, timeout=30, verify=True)
        print(f"Connection successful. Status code: {resp.status_code}")
        
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Could not connect to the website.")
        print("   Check your internet connection and try again.")
        return None
        
    except requests.exceptions.Timeout:
        print("❌ Timeout Error: Request timed out.")
        print("   The website is taking too long to respond.")
        return None
        
    except requests.exceptions.SSLError:
        print("❌ SSL Error: Certificate verification failed.")
        print("   Trying without SSL verification...")
        try:
            resp = requests.get(url, headers=headers, timeout=30, verify=False)
            print(f"Connection successful (without SSL). Status code: {resp.status_code}")
        except Exception as e:
            print(f"❌ Still failed: {e}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {e}")
        return None

    if resp.status_code != 200:
        print(f"❌ HTTP Error: {resp.status_code}")
        print(f"   Response: {resp.text[:200]}...")
        return None

    print("Parsing HTML content...")
    
    try:
        soup = BeautifulSoup(resp.text, 'html.parser')
    except Exception as e:
        print(f"❌ HTML Parsing Error: {e}")
        return None

    # Debug: Check if we can find any divs
    all_divs = soup.find_all('div')
    print(f"Found {len(all_divs)} div elements on the page")
    
    # Debug: Look for all tables on the page
    all_tables = soup.find_all('table')
    print(f"Found {len(all_tables)} tables on the page")
    
    # Debug: Print all div classes to see what's available
    div_classes = []
    for div in all_divs:
        classes = div.get('class', [])
        if classes:
            div_classes.extend(classes)
    
    unique_classes = list(set(div_classes))
    print(f"Available div classes: {unique_classes[:10]}...")
    
    # Find all tables
    tables = soup.find_all('table')
    target_table = None

    for table in tables:
        first_row = table.find('tr')
        if not first_row:
            continue
        first_cell = first_row.find('td') or first_row.find('th')
        if first_cell and 'Daily Auction Price of Small Cardamom' in first_cell.get_text():
            target_table = table
            break

    if not target_table:
        print("❌ Couldn't find the Small Cardamom table.")
        return None

    rows = target_table.find_all('tr')
    data_rows = []
    for row in rows[2:]:  # skip the first two header rows
        cells = row.find_all('td')
        if len(cells) == 8:
            data_rows.append({
                'sno': cells[0].get_text(strip=True),
                'date': cells[1].get_text(strip=True),
                'auctioneer': cells[2].get_text(strip=True),
                'lots': cells[3].get_text(strip=True),
                'total_qty': cells[4].get_text(strip=True),
                'qty_sold': cells[5].get_text(strip=True),
                'max_price': cells[6].get_text(strip=True),
                'avg_price': cells[7].get_text(strip=True)
            })

    if not data_rows:
        return None

    for row in data_rows:
        print(f"Max price: {row['max_price']}")
        print(f"Average price: {row['avg_price']}")
    
    # Also return the data for programmatic use
    return data_rows

if __name__ == "__main__":
    print("Starting cardamom price scraper...")
    result = get_today_cardamom_price()
    
    if result is None:
        print("\n❌ Scraping failed. Check the error messages above.")
        sys.exit(1)
    else:
        print(f"\n✅ Scraping completed successfully. Found {len(result)} records.")
