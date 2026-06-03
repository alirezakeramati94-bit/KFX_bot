import logging
import feedparser
import aiohttp
import asyncio
from bs4 import BeautifulSoup
from datetime import datetime
from config import NEWS_SOURCES, KEYWORDS

logger = logging.getLogger(__name__)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}


class NewsCollector:
    def __init__(self, db):
        self.db = db
    
    def contains_keyword(self, text):
        if not text:
            return False
        text_lower = text.lower()
        return any(kw.lower() in text_lower for kw in KEYWORDS)
    
    async def collect_all(self):
        total_new = 0
        active_sources = [s for s in NEWS_SOURCES if s.get('active', True)]
        
        tasks = []
        for source in active_sources:
            if source.get('rss'):
                tasks.append(self.collect_rss(source))
            else:
                tasks.append(self.collect_scrape(source))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error collecting from {active_sources[i]['name']}: {result}")
            else:
                total_new += result
        
        return total_new
    
    async def collect_rss(self, source):
        new_count = 0
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(source['rss'], headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    content = await resp.read()
            
            feed = feedparser.parse(content)
            
            for entry in feed.entries[:20]:  # Max 20 per source per check
                title = entry.get('title', '').strip()
                url = entry.get('link', '').strip()
                summary = entry.get('summary', '').strip()
                
                # Clean HTML from summary
                if summary:
                    soup = BeautifulSoup(summary, 'html.parser')
                    summary = soup.get_text()[:500]
                
                # Get image
                image_url = None
                if hasattr(entry, 'media_content') and entry.media_content:
                    image_url = entry.media_content[0].get('url')
                elif hasattr(entry, 'enclosures') and entry.enclosures:
                    for enc in entry.enclosures:
                        if 'image' in enc.get('type', ''):
                            image_url = enc.get('url')
                            break
                
                # Parse date
                pub_date = ''
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    try:
                        pub_date = datetime(*entry.published_parsed[:6]).strftime('%Y-%m-%d %H:%M')
                    except:
                        pub_date = datetime.now().strftime('%Y-%m-%d %H:%M')
                else:
                    pub_date = datetime.now().strftime('%Y-%m-%d %H:%M')
                
                if not title or not url:
                    continue
                
                # Check keywords
                if not self.contains_keyword(title + ' ' + summary):
                    continue
                
                # Check duplicate
                if self.db.news_exists(url):
                    continue
                
                # Save
                added = self.db.add_news(
                    title=title,
                    summary=summary,
                    url=url,
                    image_url=image_url,
                    source=source['name'],
                    language=source.get('language', 'en'),
                    pub_date=pub_date
                )
                
                if added:
                    new_count += 1
                    logger.info(f"New article: [{source['name']}] {title[:50]}")
        
        except Exception as e:
            logger.error(f"RSS error for {source['name']}: {e}")
        
        return new_count
    
    async def collect_scrape(self, source):
        new_count = 0
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(source['url'], headers=HEADERS, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                    html = await resp.text()
            
            soup = BeautifulSoup(html, 'html.parser')
            selector = source.get('scrape_selector', 'h3 a')
            
            articles = soup.select(selector)[:15]
            
            for article in articles:
                # Try to get title and link
                if article.name == 'a':
                    title = article.get_text().strip()
                    url = article.get('href', '')
                else:
                    link = article.find('a')
                    if not link:
                        continue
                    title = link.get_text().strip()
                    url = link.get('href', '')
                
                if not title or not url:
                    continue
                
                # Fix relative URLs
                if url.startswith('/'):
                    url = source['url'].rstrip('/') + url
                
                if not url.startswith('http'):
                    continue
                
                # Check keywords
                if not self.contains_keyword(title):
                    continue
                
                # Check duplicate
                if self.db.news_exists(url):
                    continue
                
                # Get image from page (optional, can be slow)
                image_url = None
                
                pub_date = datetime.now().strftime('%Y-%m-%d %H:%M')
                
                added = self.db.add_news(
                    title=title,
                    summary='',
                    url=url,
                    image_url=image_url,
                    source=source['name'],
                    language=source.get('language', 'en'),
                    pub_date=pub_date
                )
                
                if added:
                    new_count += 1
                    logger.info(f"New scraped article: [{source['name']}] {title[:50]}")
        
        except Exception as e:
            logger.error(f"Scrape error for {source['name']}: {e}")
        
        return new_count
