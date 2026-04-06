import asyncio
from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

SEARCH_TERMS = ["flutter developer", "react native developer", "mobile engineer"]
BASE_URL = "https://www.glassdoor.com/Job/jobs.htm?sc.keyword={query}&jobType=fulltime&remoteWorkType=1"

try:
    from fake_useragent import UserAgent
    _UA = UserAgent()
    def _get_ua():
        return _UA.random
except Exception:
    def _get_ua():
        return "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


class GlassdoorFetcher(BaseFetcher):
    platform = "glassdoor"

    async def _fetch_async(self) -> list:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("[glassdoor] playwright not installed")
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
                    await page.wait_for_selector("[data-test='jobListing']", timeout=12000)

                    cards = await page.query_selector_all("[data-test='jobListing']")
                    for card in cards[:15]:
                        title_el = await card.query_selector("[data-test='job-title']")
                        company_el = await card.query_selector("[data-test='employer-name']")
                        location_el = await card.query_selector("[data-test='emp-location']")
                        salary_el = await card.query_selector("[data-test='detailSalary']")
                        rating_el = await card.query_selector("[data-test='rating']")
                        link_el = await card.query_selector("a[href*='/job-listing/']")

                        title = await title_el.inner_text() if title_el else "Unknown"
                        company = await company_el.inner_text() if company_el else None
                        location = await location_el.inner_text() if location_el else None
                        salary = await salary_el.inner_text() if salary_el else None
                        rating = await rating_el.inner_text() if rating_el else None
                        href = await link_el.get_attribute("href") if link_el else None
                        post_url = f"https://www.glassdoor.com{href}" if href and href.startswith("/") else href

                        raw = (
                            f"{title}\n{company or ''}\n{location or ''}\n"
                            f"{salary or ''}\nRating: {rating or 'N/A'}\nFull-time"
                        )
                        posts.append({
                            "raw_text": raw,
                            "post_url": post_url,
                            "job_title": title.strip(),
                            "company_name": company.strip() if company else None,
                            "location": location.strip() if location else None,
                            "salary_raw_text": salary,
                            "platform": self.platform,
                            "fetched_at": datetime.utcnow(),
                            "pre_mode_hint": "C",
                        })

                    await asyncio.sleep(4)
                except Exception as e:
                    logger.error(f"[glassdoor] failed for '{term}': {e}")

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
