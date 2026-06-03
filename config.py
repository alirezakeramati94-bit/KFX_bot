import os

# ==================== تنظیمات اصلی ====================
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "6997775855")
CHANNEL_ID = os.getenv("CHANNEL_ID", "-1003297154308")

# بازه جمع‌آوری خودکار (دقیقه)
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "30"))

# ==================== کلمات کلیدی ====================
KEYWORDS = [
    # فارسی
    "طلا", "سکه", "دلار", "یورو", "تورم", "نرخ بهره",
    "نفت", "بورس", "ارز", "فارکس", "بیت کوین",
    "فدرال رزرو", "بانک مرکزی", "تحریم", "نرخ ارز",
    # انگلیسی
    "gold", "dollar", "inflation", "interest rate", "fed",
    "oil", "bitcoin", "forex", "euro", "silver",
    "rate hike", "rate cut", "CPI", "GDP", "NFP",
    "FOMC", "ECB", "BOE", "bank of england",
    "XAU", "crude oil", "brent",
]

# ==================== منابع خبری ====================
NEWS_SOURCES = [
    # خارجی با RSS
    {
        "name": "FXStreet",
        "url": "https://www.fxstreet.com",
        "rss": "https://www.fxstreet.com/rss/news",
        "language": "en",
        "active": True,
    },
    {
        "name": "ForexFactory",
        "url": "https://www.forexfactory.com",
        "rss": "https://www.forexfactory.com/rss",
        "language": "en",
        "active": True,
    },
    {
        "name": "Investing.com",
        "url": "https://www.investing.com",
        "rss": "https://www.investing.com/rss/news.rss",
        "language": "en",
        "active": True,
    },
    {
        "name": "Reuters",
        "url": "https://www.reuters.com",
        "rss": "https://feeds.reuters.com/reuters/businessNews",
        "language": "en",
        "active": True,
    },
    # خارجی بدون RSS (scraping)
    {
        "name": "CNBC",
        "url": "https://www.cnbc.com/finance/",
        "rss": None,
        "scrape_selector": "div.Card-title",
        "language": "en",
        "active": True,
    },
    # ایرانی با RSS
    {
        "name": "تسنیم",
        "url": "https://www.tasnimnews.com",
        "rss": "https://www.tasnimnews.com/fa/rss/feed/0/8/0/",
        "language": "fa",
        "active": True,
    },
    {
        "name": "فارس‌نیوز",
        "url": "https://www.farsnews.ir",
        "rss": "https://www.farsnews.ir/rss",
        "language": "fa",
        "active": True,
    },
    {
        "name": "دنیای اقتصاد",
        "url": "https://donya-e-eqtesad.com",
        "rss": "https://donya-e-eqtesad.com/rss",
        "language": "fa",
        "active": True,
    },
    {
        "name": "اقتصادنیوز",
        "url": "https://www.eghtesadnews.com",
        "rss": "https://www.eghtesadnews.com/rss",
        "language": "fa",
        "active": True,
    },
    # ایرانی بدون RSS (scraping)
    {
        "name": "TGJU",
        "url": "https://www.tgju.org",
        "rss": None,
        "scrape_selector": "div.market-table",
        "language": "fa",
        "active": True,
    },
]

# ==================== تنظیمات انتشار ====================
POST_FOOTER = "\n\n🔗 کانال KFX: @keramatiFX"
WATERMARK_TEXT = "KFX | @keramatiFX"
MAX_SUMMARY_LENGTH = 300  # حداکثر طول خلاصه در پست
