from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher


class FacebookLeadFetcher(BaseFetcher):
    """
    Facebook Groups require login — automated scraping is not feasible
    without Selenium + a logged-in session, which risks account bans.

    Workflow:
      1. Manually copy post text from a Facebook group and call process_text_paste()
      2. Take a screenshot and call process_screenshot()

    High-value Gulf/MENA groups to monitor manually:
      - UAE App Developers
      - Saudi Arabia Tech & Startups
      - Dubai Entrepreneurs Network
      - MENA Founders & Startups
    """

    platform = "facebook_manual"

    def fetch(self) -> list:
        return []

    def process_screenshot(self, image_path: str) -> dict:
        try:
            from pipeline.ocr_reader import extract_text_from_image
            text = extract_text_from_image(image_path)
        except Exception as e:
            logger.error(f"[facebook_manual] OCR failed: {e}")
            text = ""

        return {
            "raw_text": text,
            "post_url": None,
            "platform": self.platform,
            "fetched_at": datetime.utcnow(),
            "pre_mode_hint": "A",
        }

    def process_text_paste(self, text: str) -> dict:
        return {
            "raw_text": text.strip(),
            "post_url": None,
            "platform": self.platform,
            "fetched_at": datetime.utcnow(),
            "pre_mode_hint": "A",
        }
