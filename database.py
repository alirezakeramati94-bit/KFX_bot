import sqlite3
import logging
from datetime import datetime, timedelta
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_PATH = "kfx_news.db"


class Database:
    def __init__(self):
        self.create_tables()
    
    @contextmanager
    def get_conn(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def create_tables(self):
        with self.get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS news (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    summary TEXT,
                    url TEXT UNIQUE NOT NULL,
                    image_url TEXT,
                    source TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    pub_date TEXT,
                    collected_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    published_at TEXT,
                    url_hash TEXT UNIQUE
                );
                
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
                
                CREATE INDEX IF NOT EXISTS idx_news_status ON news(status);
                CREATE INDEX IF NOT EXISTS idx_news_source ON news(source);
                CREATE INDEX IF NOT EXISTS idx_news_collected ON news(collected_at);
            """)
        logger.info("Database initialized.")
    
    def news_exists(self, url):
        import hashlib
        url_hash = hashlib.md5(url.encode()).hexdigest()
        with self.get_conn() as conn:
            result = conn.execute(
                "SELECT id FROM news WHERE url_hash = ? OR url = ?",
                (url_hash, url)
            ).fetchone()
        return result is not None
    
    def add_news(self, title, summary, url, image_url, source, language, pub_date):
        import hashlib
        url_hash = hashlib.md5(url.encode()).hexdigest()
        try:
            with self.get_conn() as conn:
                conn.execute("""
                    INSERT INTO news (title, summary, url, image_url, source, language, pub_date, url_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (title, summary, url, image_url, source, language, pub_date, url_hash))
            return True
        except sqlite3.IntegrityError:
            return False
    
    def get_pending_news(self, limit=10):
        with self.get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM news WHERE status = 'pending' ORDER BY collected_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [dict(row) for row in rows]
    
    def get_pending_count(self):
        with self.get_conn() as conn:
            result = conn.execute(
                "SELECT COUNT(*) as count FROM news WHERE status = 'pending'"
            ).fetchone()
        return result['count']
    
    def get_news_by_id(self, news_id):
        with self.get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM news WHERE id = ?", (news_id,)
            ).fetchone()
        return dict(row) if row else None
    
    def get_recent_news(self, limit=10):
        with self.get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM news ORDER BY collected_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [dict(row) for row in rows]
    
    def mark_as_published(self, news_id):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE news SET status = 'published', published_at = ? WHERE id = ?",
                (datetime.now().isoformat(), news_id)
            )
    
    def mark_as_rejected(self, news_id):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE news SET status = 'rejected' WHERE id = ?",
                (news_id,)
            )
    
    def update_news_title(self, news_id, new_title):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE news SET title = ? WHERE id = ?",
                (new_title, news_id)
            )
    
    def update_news_summary(self, news_id, new_summary):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE news SET summary = ? WHERE id = ?",
                (new_summary, news_id)
            )
    
    def get_stats(self):
        today = datetime.now().date().isoformat()
        week_ago = (datetime.now() - timedelta(days=7)).isoformat()
        
        with self.get_conn() as conn:
            total = conn.execute("SELECT COUNT(*) as c FROM news").fetchone()['c']
            published = conn.execute("SELECT COUNT(*) as c FROM news WHERE status='published'").fetchone()['c']
            rejected = conn.execute("SELECT COUNT(*) as c FROM news WHERE status='rejected'").fetchone()['c']
            pending = conn.execute("SELECT COUNT(*) as c FROM news WHERE status='pending'").fetchone()['c']
            today_count = conn.execute(
                "SELECT COUNT(*) as c FROM news WHERE date(collected_at) = ?", (today,)
            ).fetchone()['c']
            week_count = conn.execute(
                "SELECT COUNT(*) as c FROM news WHERE collected_at >= ?", (week_ago,)
            ).fetchone()['c']
            top_source = conn.execute(
                "SELECT source, COUNT(*) as c FROM news GROUP BY source ORDER BY c DESC LIMIT 1"
            ).fetchone()
        
        return {
            'total': total,
            'published': published,
            'rejected': rejected,
            'pending': pending,
            'today': today_count,
            'this_week': week_count,
            'top_source': top_source['source'] if top_source else 'N/A',
        }
