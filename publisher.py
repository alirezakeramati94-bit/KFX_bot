import logging
import aiohttp
from telegram import Bot
from telegram.error import TelegramError
from config import CHANNEL_ID, POST_FOOTER, MAX_SUMMARY_LENGTH
from helpers import generate_hashtags

logger = logging.getLogger(__name__)


class Publisher:
    def __init__(self, bot: Bot):
        self.bot = bot
    
    async def publish_news(self, news: dict) -> bool:
        try:
            hashtags = generate_hashtags(news['title'] + ' ' + (news['summary'] or ''))
            
            # Build post text
            summary = news.get('summary', '')
            if summary and len(summary) > MAX_SUMMARY_LENGTH:
                summary = summary[:MAX_SUMMARY_LENGTH] + '...'
            
            text = f"📌 *{news['title']}*\n\n"
            
            if summary:
                text += f"{summary}\n\n"
            
            text += f"🔗 [منبع: {news['source']}]({news['url']})\n"
            text += f"{hashtags}"
            text += POST_FOOTER
            
            # Try to send with image if available
            if news.get('image_url'):
                try:
                    await self.bot.send_photo(
                        chat_id=CHANNEL_ID,
                        photo=news['image_url'],
                        caption=text,
                        parse_mode='Markdown'
                    )
                    return True
                except TelegramError:
                    # If image fails, send as text
                    pass
            
            # Send as text
            await self.bot.send_message(
                chat_id=CHANNEL_ID,
                text=text,
                parse_mode='Markdown',
                disable_web_page_preview=False
            )
            return True
        
        except TelegramError as e:
            logger.error(f"Telegram error publishing news {news['id']}: {e}")
            return False
        except Exception as e:
            logger.error(f"Error publishing news {news['id']}: {e}")
            return False
