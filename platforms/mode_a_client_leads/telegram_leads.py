import os, asyncio
from datetime import datetime
from loguru import logger
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

# Telegram group usernames to monitor — comma-separated in env var
# e.g. TELEGRAM_GROUPS=dubaitech,gulf_startups,me_founders
DEFAULT_GROUPS = []


class TelegramLeadFetcher(BaseFetcher):
    platform = "telegram"

    def _get_groups(self) -> list:
        raw = os.getenv("TELEGRAM_GROUPS", "")
        return [g.strip() for g in raw.split(",") if g.strip()] or DEFAULT_GROUPS

    async def _fetch_async(self) -> list:
        try:
            from telethon import TelegramClient
        except ImportError:
            logger.error("[telegram] telethon not installed — pip install telethon")
            return []

        api_id = os.getenv("TELEGRAM_API_ID")
        api_hash = os.getenv("TELEGRAM_API_HASH")
        phone = os.getenv("TELEGRAM_PHONE")

        if not api_id or not api_hash:
            logger.warning("[telegram] TELEGRAM_API_ID / TELEGRAM_API_HASH not set — skipping")
            return []

        groups = self._get_groups()
        if not groups:
            logger.warning("[telegram] No TELEGRAM_GROUPS configured — skipping")
            return []

        posts = []
        client = TelegramClient("telegram_session", int(api_id), api_hash)
        try:
            await client.start(phone=phone)
            for group in groups:
                try:
                    entity = await client.get_entity(group)
                    async for msg in client.iter_messages(entity, limit=200):
                        if not msg.text or len(msg.text) < 20:
                            continue
                        sender_name = None
                        if msg.sender:
                            fname = getattr(msg.sender, "first_name", "") or ""
                            lname = getattr(msg.sender, "last_name", "") or ""
                            sender_name = f"{fname} {lname}".strip() or getattr(msg.sender, "username", None)
                        posts.append({
                            "raw_text": msg.text,
                            "post_url": None,
                            "platform": self.platform,
                            "poster_name": sender_name,
                            "fetched_at": msg.date or datetime.utcnow(),
                            "group": group,
                            "pre_mode_hint": "A",
                        })
                except Exception as e:
                    logger.error(f"[telegram] group '{group}' failed: {e}")
        finally:
            await client.disconnect()

        return posts

    def fetch(self) -> list:
        try:
            return asyncio.run(self._fetch_async())
        except RuntimeError:
            # Already inside an event loop (e.g. Jupyter)
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(self._fetch_async())
            finally:
                loop.close()
