import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from config import BOT_TOKEN, ADMIN_CHAT_ID
from database import Database
from news_collector import NewsCollector
from price_fetcher import PriceFetcher
from publisher import Publisher
from helpers import generate_hashtags, get_source_emoji

# Logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('kfx_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# States for conversation
EDIT_TITLE, EDIT_BODY = range(2)

db = Database()
news_collector = NewsCollector(db)
price_fetcher = PriceFetcher()
publisher = None  # Will be initialized with bot instance


def admin_only(func):
    """Decorator to restrict access to admin only"""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if str(user_id) != str(ADMIN_CHAT_ID):
            await update.message.reply_text("⛔ دسترسی غیرمجاز")
            return
        return await func(update, context)
    return wrapper


# ==================== MAIN MENU ====================

@admin_only
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("📰 اخبار", callback_data="menu_news"),
            InlineKeyboardButton("💰 بازار", callback_data="menu_market"),
        ],
        [
            InlineKeyboardButton("⚙️ تنظیمات", callback_data="menu_settings"),
            InlineKeyboardButton("📊 آمار", callback_data="menu_stats"),
        ],
        [
            InlineKeyboardButton("🔄 جمع‌آوری دستی", callback_data="collect_now"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = (
        "🤖 *KFX News Bot*\n"
        "━━━━━━━━━━━━━━━\n"
        "سیستم مدیریت اخبار و انتشار\n\n"
        "یک گزینه انتخاب کنید:"
    )
    
    if update.message:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')


# ==================== NEWS MENU ====================

async def menu_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🔔 خبرهای منتظر تایید", callback_data="news_pending")],
        [InlineKeyboardButton("📋 ۱۰ خبر آخر", callback_data="news_recent")],
        [InlineKeyboardButton("✅ اخبار منتشرشده", callback_data="news_published")],
        [InlineKeyboardButton("🔍 جستجو", callback_data="news_search")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    pending_count = db.get_pending_count()
    
    await query.edit_message_text(
        f"📰 *مدیریت اخبار*\n━━━━━━━━━━━━━━━\n"
        f"🔔 منتظر تایید: *{pending_count}* خبر\n\n"
        "یک گزینه انتخاب کنید:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def news_pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_list = db.get_pending_news(limit=1)
    
    if not news_list:
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_news")]]
        await query.edit_message_text(
            "✅ هیچ خبر منتظر تاییدی وجود ندارد.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    news = news_list[0]
    await send_news_for_review(query, news, context)


async def send_news_for_review(query_or_message, news, context, edit=True):
    """Send a news item for admin review"""
    source_emoji = get_source_emoji(news['source'])
    
    # Prepare hashtags
    hashtags = generate_hashtags(news['title'] + ' ' + (news['summary'] or ''))
    
    text = (
        f"{source_emoji} *منبع:* {news['source']}\n"
        f"🕐 *زمان:* {news['pub_date']}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📌 *عنوان:*\n{news['title']}\n\n"
    )
    
    if news['summary']:
        text += f"📝 *خلاصه:*\n{news['summary']}\n\n"
    
    if news['image_url']:
        text += f"🖼 تصویر موجود است\n\n"
    
    text += f"🔗 [مشاهده خبر اصلی]({news['url']})\n"
    text += f"━━━━━━━━━━━━━━━\n"
    text += f"🏷 *هشتگ‌ها:* {hashtags}"
    
    keyboard = [
        [
            InlineKeyboardButton("✅ تایید و انتشار", callback_data=f"approve_{news['id']}"),
            InlineKeyboardButton("❌ رد", callback_data=f"reject_{news['id']}"),
        ],
        [
            InlineKeyboardButton("✏️ ویرایش عنوان", callback_data=f"edit_title_{news['id']}"),
            InlineKeyboardButton("📝 ویرایش متن", callback_data=f"edit_body_{news['id']}"),
        ],
        [
            InlineKeyboardButton("⏭ خبر بعدی", callback_data="news_pending"),
            InlineKeyboardButton("🔙 بازگشت", callback_data="menu_news"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if edit:
        await query_or_message.edit_message_text(
            text, reply_markup=reply_markup,
            parse_mode='Markdown', disable_web_page_preview=True
        )
    else:
        await query_or_message.message.reply_text(
            text, reply_markup=reply_markup,
            parse_mode='Markdown', disable_web_page_preview=True
        )


async def approve_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_id = int(query.data.split('_')[1])
    news = db.get_news_by_id(news_id)
    
    if not news:
        await query.edit_message_text("❌ خبر یافت نشد.")
        return
    
    # Publish to channel
    success = await publisher.publish_news(news)
    
    if success:
        db.mark_as_published(news_id)
        
        # Check for more pending
        pending_count = db.get_pending_count()
        
        keyboard = []
        if pending_count > 0:
            keyboard.append([InlineKeyboardButton(f"📰 {pending_count} خبر دیگر باقی‌مانده", callback_data="news_pending")])
        keyboard.append([InlineKeyboardButton("🔙 منوی اخبار", callback_data="menu_news")])
        
        await query.edit_message_text(
            f"✅ *خبر با موفقیت منتشر شد!*\n\n"
            f"📌 {news['title'][:50]}...\n\n"
            f"🔔 خبرهای منتظر: {pending_count}",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    else:
        await query.edit_message_text("❌ خطا در انتشار خبر. لطفاً دوباره تلاش کنید.")


async def reject_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_id = int(query.data.split('_')[1])
    db.mark_as_rejected(news_id)
    
    pending_count = db.get_pending_count()
    
    keyboard = []
    if pending_count > 0:
        keyboard.append([InlineKeyboardButton(f"📰 {pending_count} خبر دیگر", callback_data="news_pending")])
    keyboard.append([InlineKeyboardButton("🔙 منوی اخبار", callback_data="menu_news")])
    
    await query.edit_message_text(
        f"❌ خبر رد شد.\n🔔 خبرهای منتظر: {pending_count}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def edit_title_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_id = int(query.data.split('_')[2])
    context.user_data['editing_news_id'] = news_id
    context.user_data['editing_field'] = 'title'
    
    news = db.get_news_by_id(news_id)
    
    keyboard = [[InlineKeyboardButton("❌ لغو", callback_data=f"cancel_edit_{news_id}")]]
    
    await query.edit_message_text(
        f"✏️ *ویرایش عنوان*\n\n"
        f"عنوان فعلی:\n`{news['title']}`\n\n"
        f"عنوان جدید را بنویسید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
    
    return EDIT_TITLE


async def edit_body_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_id = int(query.data.split('_')[2])
    context.user_data['editing_news_id'] = news_id
    context.user_data['editing_field'] = 'body'
    
    news = db.get_news_by_id(news_id)
    
    keyboard = [[InlineKeyboardButton("❌ لغو", callback_data=f"cancel_edit_{news_id}")]]
    
    current_text = news['summary'] or news['title']
    
    await query.edit_message_text(
        f"📝 *ویرایش متن*\n\n"
        f"متن فعلی:\n`{current_text[:200]}`\n\n"
        f"متن جدید را بنویسید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
    
    return EDIT_BODY


async def save_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    news_id = context.user_data.get('editing_news_id')
    field = context.user_data.get('editing_field')
    new_text = update.message.text
    
    if not news_id:
        await update.message.reply_text("❌ خطا در ویرایش.")
        return ConversationHandler.END
    
    if field == 'title':
        db.update_news_title(news_id, new_text)
        await update.message.reply_text("✅ عنوان با موفقیت ویرایش شد.")
    elif field == 'body':
        db.update_news_summary(news_id, new_text)
        await update.message.reply_text("✅ متن با موفقیت ویرایش شد.")
    
    news = db.get_news_by_id(news_id)
    await send_news_for_review(update, news, context, edit=False)
    
    return ConversationHandler.END


async def cancel_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_id = int(query.data.split('_')[2])
    news = db.get_news_by_id(news_id)
    await send_news_for_review(query, news, context)
    
    return ConversationHandler.END


async def news_recent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    news_list = db.get_recent_news(limit=10)
    
    if not news_list:
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_news")]]
        await query.edit_message_text(
            "📭 هنوز خبری جمع‌آوری نشده.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    text = "📋 *۱۰ خبر آخر:*\n━━━━━━━━━━━━━━━\n\n"
    
    for i, news in enumerate(news_list, 1):
        status = "✅" if news['status'] == 'published' else ("❌" if news['status'] == 'rejected' else "⏳")
        text += f"{i}. {status} [{news['title'][:50]}...]({news['url']})\n"
        text += f"   📌 {news['source']} | {news['pub_date'][:10]}\n\n"
    
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_news")]]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown',
        disable_web_page_preview=True
    )


# ==================== MARKET MENU ====================

async def menu_market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text("⏳ در حال دریافت قیمت‌ها...")
    
    prices = await price_fetcher.get_all_prices()
    
    text = "💰 *قیمت‌های لحظه‌ای*\n━━━━━━━━━━━━━━━\n\n"
    
    text += f"🥇 *طلا (انس):* ${prices.get('gold_oz', 'N/A')}\n"
    text += f"🥇 *طلا (مثقال):* {prices.get('gold_mesghal', 'N/A')} تومان\n"
    text += f"🪙 *سکه امامی:* {prices.get('coin', 'N/A')} تومان\n\n"
    text += f"💵 *دلار:* {prices.get('usd', 'N/A')} تومان\n"
    text += f"💶 *یورو:* {prices.get('eur', 'N/A')} تومان\n\n"
    text += f"₿ *بیت‌کوین:* ${prices.get('btc', 'N/A')}\n"
    text += f"🛢 *نفت برنت:* ${prices.get('oil', 'N/A')}\n\n"
    text += f"🕐 آخرین بروزرسانی: {prices.get('updated_at', 'N/A')}"
    
    keyboard = [
        [InlineKeyboardButton("🔄 بروزرسانی", callback_data="menu_market")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")],
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


# ==================== SETTINGS MENU ====================

async def menu_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    from config import KEYWORDS, CHECK_INTERVAL_MINUTES
    
    keywords_preview = ', '.join(KEYWORDS[:5]) + ('...' if len(KEYWORDS) > 5 else '')
    
    keyboard = [
        [InlineKeyboardButton("🔑 مدیریت کلمات کلیدی", callback_data="settings_keywords")],
        [InlineKeyboardButton("📡 مدیریت منابع", callback_data="settings_sources")],
        [InlineKeyboardButton("⏰ بازه جمع‌آوری", callback_data="settings_interval")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")],
    ]
    
    await query.edit_message_text(
        f"⚙️ *تنظیمات*\n━━━━━━━━━━━━━━━\n\n"
        f"🔑 کلمات کلیدی: `{keywords_preview}`\n"
        f"⏰ بازه جمع‌آوری: هر {CHECK_INTERVAL_MINUTES} دقیقه\n",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


async def settings_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    from config import KEYWORDS
    
    keywords_text = '\n'.join([f"• {kw}" for kw in KEYWORDS])
    
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_settings")]]
    
    await query.edit_message_text(
        f"🔑 *کلمات کلیدی فعال:*\n━━━━━━━━━━━━━━━\n\n{keywords_text}\n\n"
        f"برای تغییر کلمات کلیدی، فایل `config.py` را ویرایش کنید.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


async def settings_sources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    from config import NEWS_SOURCES
    
    sources_text = ''
    for source in NEWS_SOURCES:
        method = "RSS ✅" if source.get('rss') else "Scraping ⚠️"
        sources_text += f"• *{source['name']}* — {method}\n"
    
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="menu_settings")]]
    
    await query.edit_message_text(
        f"📡 *منابع خبری:*\n━━━━━━━━━━━━━━━\n\n{sources_text}",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


# ==================== STATS MENU ====================

async def menu_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    stats = db.get_stats()
    
    keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")]]
    
    await query.edit_message_text(
        f"📊 *آمار سیستم*\n━━━━━━━━━━━━━━━\n\n"
        f"📰 کل اخبار جمع‌آوری‌شده: *{stats['total']}*\n"
        f"✅ منتشرشده: *{stats['published']}*\n"
        f"❌ ردشده: *{stats['rejected']}*\n"
        f"⏳ منتظر تایید: *{stats['pending']}*\n\n"
        f"📅 امروز: *{stats['today']}* خبر\n"
        f"📅 این هفته: *{stats['this_week']}* خبر\n\n"
        f"🏆 پرتکرارترین منبع: *{stats['top_source']}*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


# ==================== COLLECT NOW ====================

async def collect_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text("⏳ در حال جمع‌آوری اخبار...")
    
    new_count = await news_collector.collect_all()
    
    keyboard = [
        [InlineKeyboardButton("📰 مشاهده اخبار جدید", callback_data="news_pending")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="back_main")],
    ]
    
    await query.edit_message_text(
        f"✅ جمع‌آوری کامل شد!\n\n"
        f"📰 *{new_count}* خبر جدید یافت شد.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )


# ==================== HELPERS ====================
# توابع کمکی از helpers.py ایمپورت شدن


async def back_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


# ==================== AUTO COLLECT LOOP ====================

async def auto_collect_loop(bot):
    """Background loop to collect news automatically"""
    from config import CHECK_INTERVAL_MINUTES
    await asyncio.sleep(30)  # Wait 30 seconds before first run
    
    while True:
        try:
            logger.info("Starting auto news collection...")
            new_count = await news_collector.collect_all()
            
            if new_count > 0:
                await bot.send_message(
                    chat_id=ADMIN_CHAT_ID,
                    text=f"🔔 *{new_count} خبر جدید* جمع‌آوری شد!\n\n"
                         f"برای مشاهده و تایید /start بزنید.",
                    parse_mode='Markdown'
                )
                logger.info(f"Auto collection done. {new_count} new articles.")
            else:
                logger.info("Auto collection done. No new articles.")
                
        except Exception as e:
            logger.error(f"Error in auto collect loop: {e}")
        
        await asyncio.sleep(CHECK_INTERVAL_MINUTES * 60)


# ==================== MAIN ====================

async def main():
    global publisher

    app = Application.builder().token(BOT_TOKEN).build()
    publisher = Publisher(app.bot)

    # Conversation handler for editing
    edit_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(edit_title_start, pattern=r'^edit_title_\d+$'),
            CallbackQueryHandler(edit_body_start, pattern=r'^edit_body_\d+$'),
        ],
        states={
            EDIT_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_edit)],
            EDIT_BODY: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_edit)],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_edit, pattern=r'^cancel_edit_\d+$'),
        ],
        per_message=True
    )

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(edit_conv)
    app.add_handler(CallbackQueryHandler(menu_news, pattern="^menu_news$"))
    app.add_handler(CallbackQueryHandler(menu_market, pattern="^menu_market$"))
    app.add_handler(CallbackQueryHandler(menu_settings, pattern="^menu_settings$"))
    app.add_handler(CallbackQueryHandler(menu_stats, pattern="^menu_stats$"))
    app.add_handler(CallbackQueryHandler(news_pending, pattern="^news_pending$"))
    app.add_handler(CallbackQueryHandler(news_recent, pattern="^news_recent$"))
    app.add_handler(CallbackQueryHandler(approve_news, pattern=r'^approve_\d+$'))
    app.add_handler(CallbackQueryHandler(reject_news, pattern=r'^reject_\d+$'))
    app.add_handler(CallbackQueryHandler(collect_now, pattern="^collect_now$"))
    app.add_handler(CallbackQueryHandler(settings_keywords, pattern="^settings_keywords$"))
    app.add_handler(CallbackQueryHandler(settings_sources, pattern="^settings_sources$"))
    app.add_handler(CallbackQueryHandler(back_main, pattern="^back_main$"))

    logger.info("KFX Bot started!")

    async with app:
        await app.start()
        await app.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        
        # Start auto collect in background
        collect_task = asyncio.create_task(auto_collect_loop(app.bot))
        
        try:
            # Keep running until interrupted
            await asyncio.Event().wait()
        except (KeyboardInterrupt, SystemExit):
            collect_task.cancel()
        finally:
            await app.updater.stop()
            await app.stop()


if __name__ == '__main__':
    asyncio.run(main())
