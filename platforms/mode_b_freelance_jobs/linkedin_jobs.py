import asyncio
from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

SEARCH_TERMS = [
    "flutter developer contract",
    "react native developer contract",
    "mobile developer contract remote",
    "iOS developer freelance",
    "android developer contract",
]
# f_JT=C = Contract filter, f_WT=2 = Remote
BASE_URL = (
    "https://www.linkedin.com/jobs/search/?keywords={query}"
    "&f_JT=C&f_WT=2&sortBy=DD"
)

try:
    from fake_useragent import UserAgent
    _UA = UserAgent()
    def _get_ua():
        return _UA.random
except Exception:
    def _get_ua():
        return "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


class LinkedInJobsFetcher(BaseFetcher):
    platform = "linkedin_jobs_contract"

    async def _fetch_async(self) -> list:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("[linkedin_jobs] playwright not installed — pip install playwright")
            return []

        posts = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=_get_ua())
            page = await context.new_page()

            for term in SEARCH_TERMS:
                try:
                    url = BASE_URL.format(query=term.replace(" ", "%20"))
                    await page.goto(url, timeout=30000)
                    await page.wait_for_selector(".job-search-card", timeout=10000)

                    cards = await page.query_selector_all(".job-search-card")
                    for card in cards[:20]:
                        title_el = await card.query_selector(".base-search-card__title")
                        company_el = await card.query_selector(".base-search-card__subtitle")
                        location_el = await card.query_selector(".job-search-card__location")
                        link_el = await card.query_selector("a.base-card__full-link")

                        title = await title_el.inner_text() if title_el else "Unknown"
                        company = await company_el.inner_text() if company_el else None
                        location = await location_el.inner_text() if location_el else None
                        href = await link_el.get_attribute("href") if link_el else None

                        raw = f"{title}\n{company or ''}\n{location or ''}\nContract | Remote"
                        posts.append({
                            "raw_text": raw,
                            "post_url": href,
                            "job_title": title.strip(),
                            "company_name": company.strip() if company else None,
                            "location": location.strip() if location else None,
                            "platform": self.platform,
                            "fetched_at": datetime.utcnow(),
                            "is_remote": True,
                            "pre_mode_hint": "B",
                        })

                    await asyncio.sleep(4)
                except Exception as e:
                    logger.error(f"[linkedin_jobs] failed for '{term}': {e}")

            await browser.close()
        return posts

    def fetch(self) -> list:
        try:
            return asyncio.run(self._fetch_async())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(self._fetch_async())
            finally:
                loop.close()
