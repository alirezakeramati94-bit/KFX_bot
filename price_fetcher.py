import aiohttp
import logging
from bs4 import BeautifulSoup
from datetime import datetime

logger = logging.getLogger(__name__)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}


class PriceFetcher:
    
    async def get_all_prices(self):
        prices = {}
        
        try:
            tgju = await self.get_tgju_prices()
            prices.update(tgju)
        except Exception as e:
            logger.error(f"TGJU price error: {e}")
        
        try:
            gold_oz = await self.get_gold_oz()
            prices['gold_oz'] = gold_oz
        except Exception as e:
            logger.error(f"Gold oz price error: {e}")
        
        try:
            oil = await self.get_oil_price()
            prices['oil'] = oil
        except Exception as e:
            logger.error(f"Oil price error: {e}")
        
        try:
            btc = await self.get_btc_price()
            prices['btc'] = btc
        except Exception as e:
            logger.error(f"BTC price error: {e}")
        
        prices['updated_at'] = datetime.now().strftime('%H:%M:%S')
        return prices
    
    async def get_tgju_prices(self):
        prices = {}
        url = "https://www.tgju.org/"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                html = await resp.text()
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Try to find price data
        price_map = {
            'usd': ['آزاد', 'دلار آزاد', 'usd'],
            'eur': ['یورو', 'euro'],
            'gold_mesghal': ['مثقال طلا', 'طلای ۱۸', '18 عیار'],
            'coin': ['سکه امامی', 'coin'],
        }
        
        # Simple approach - look for spans with price data
        for key, keywords in price_map.items():
            try:
                # Look through table rows
                rows = soup.find_all('tr')
                for row in rows:
                    text = row.get_text().lower()
                    if any(kw.lower() in text for kw in keywords):
                        # Find price in row
                        tds = row.find_all('td')
                        for td in tds:
                            td_text = td.get_text().strip().replace(',', '')
                            if td_text.isdigit() and len(td_text) > 4:
                                prices[key] = f"{int(td_text):,}"
                                break
                        if key in prices:
                            break
            except:
                pass
        
        return prices
    
    async def get_gold_oz(self):
        """Get gold price in USD per ounce from public API"""
        try:
            url = "https://api.metals.live/v1/spot/gold"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if isinstance(data, list) and data:
                            price = data[0].get('price', 0)
                            return f"{price:,.2f}"
        except:
            pass
        
        # Fallback: try another source
        try:
            url = "https://www.goldapi.io/api/XAU/USD"
            # This needs API key, skip
            pass
        except:
            pass
        
        return "N/A"
    
    async def get_oil_price(self):
        """Get Brent crude oil price"""
        try:
            url = "https://query1.finance.yahoo.com/v8/finance/chart/BZ=F?interval=1d&range=1d"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        price = data['chart']['result'][0]['meta']['regularMarketPrice']
                        return f"{price:.2f}"
        except:
            pass
        return "N/A"
    
    async def get_btc_price(self):
        """Get Bitcoin price from CoinGecko (free API)"""
        try:
            url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        price = data['bitcoin']['usd']
                        return f"{price:,}"
        except:
            pass
        return "N/A"
