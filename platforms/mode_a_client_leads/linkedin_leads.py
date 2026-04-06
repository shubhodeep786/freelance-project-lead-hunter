from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher


class LinkedInLeadFetcher(BaseFetcher):
    """
    LinkedIn requires authentication for API access.
    This module handles the manual paste / screenshot workflow.

    Automated scraping is not provided here because LinkedIn actively
    blocks it and violates their ToS. Instead:
      1. Copy the post text from LinkedIn and call process_text_paste()
      2. Take a screenshot and call process_screenshot()
    """

    platform = "linkedin_manual"

    def fetch(self) -> list:
        # Manual mode — not automated
        return []

    def process_screenshot(self, image_path: str) -> dict:
        try:
            from pipeline.ocr_reader import extract_text_from_image
            text = extract_text_from_image(image_path)
        except Exception as e:
            logger.error(f"[linkedin_manual] OCR failed: {e}")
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
