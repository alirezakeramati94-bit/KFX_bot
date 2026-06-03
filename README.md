# 🤖 KFX News Bot

سیستم جمع‌آوری و انتشار اخبار بازارهای مالی برای کانال تلگرام KFX

---

## 📁 ساختار فایل‌ها

```
kfx_bot/
├── bot.py              # فایل اصلی ربات
├── config.py           # تنظیمات (کلمات کلیدی، منابع)
├── database.py         # دیتابیس SQLite
├── news_collector.py   # جمع‌آوری اخبار
├── price_fetcher.py    # دریافت قیمت‌ها
├── publisher.py        # انتشار در کانال
├── requirements.txt    # کتابخانه‌ها
├── railway.toml        # تنظیمات Railway
└── .env.example        # نمونه متغیرهای محیطی
```

---

## 🚀 راه‌اندازی روی Railway

### مرحله ۱ — آماده‌سازی GitHub
1. برو به github.com و یه اکانت بساز (اگه نداری)
2. یه repository جدید بساز به اسم `kfx-bot`
3. همه فایل‌ها رو آپلود کن (به جز .env)

### مرحله ۲ — اتصال Railway به GitHub
1. برو به railway.app
2. روی **+ New Project** کلیک کن
3. انتخاب کن **Deploy from GitHub repo**
4. repository ای که ساختی رو انتخاب کن

### مرحله ۳ — تنظیم Environment Variables
در Railway، روی پروژه‌ات کلیک کن، بعد:
- برو به **Variables**
- این موارد رو اضافه کن:

```
BOT_TOKEN = توکن_ربات_از_BotFather
ADMIN_CHAT_ID = 6997775855
CHANNEL_ID = -1003297154308
CHECK_INTERVAL_MINUTES = 30
```

### مرحله ۴ — Deploy
Railway خودکار deploy می‌کنه. بعد از چند دقیقه ربات آنلاینه!

---

## ⚙️ تنظیمات

### تغییر کلمات کلیدی
فایل `config.py` رو باز کن و در بخش `KEYWORDS` کلمات مورد نظر رو اضافه یا حذف کن.

### اضافه کردن منبع جدید
در `config.py` بخش `NEWS_SOURCES` یه آیتم جدید اضافه کن:
```python
{
    "name": "اسم منبع",
    "url": "آدرس سایت",
    "rss": "آدرس RSS یا None",
    "language": "fa یا en",
    "active": True,
}
```

### تغییر بازه جمع‌آوری
در Railway، مقدار `CHECK_INTERVAL_MINUTES` رو تغییر بده.

---

## 📱 نحوه استفاده

1. `/start` بزن
2. از منوی اصلی گزینه مورد نظر رو انتخاب کن
3. خبرهای جدید هر X دقیقه یکبار به صورت اتوماتیک جمع‌آوری میشن
4. وقتی خبر جدید آمد، ربات بهت اطلاع میده
5. خبر رو تایید، رد یا ویرایش کن

---

## 🔒 نکات امنیتی

- هرگز توکن ربات رو در GitHub آپلود نکن
- فایل `.env` رو در `.gitignore` نگه دار
- فقط ADMIN_CHAT_ID دسترسی به ربات داره

---

## 📞 پشتیبانی
@keramatiFX
