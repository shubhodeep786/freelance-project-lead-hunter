import os
from loguru import logger


def _format_lead_alert(item: dict) -> str:
    mode = item.get("mode", "?")
    score = item.get("composite_score", 0)
    platform = item.get("source_platform", item.get("platform", "unknown"))
    url = item.get("post_url") or "No URL"

    if mode == "A":
        headline = item.get("project_headline", "Client Lead")
        budget = item.get("budget_raw_text") or "Budget not stated"
        poster = item.get("poster_name") or "Unknown"
        return (
            f"🎯 *NEW CLIENT LEAD* — Score: {score}/100\n"
            f"Platform: {platform}\n"
            f"Headline: {headline}\n"
            f"Poster: {poster}\n"
            f"Budget: {budget}\n"
            f"URL: {url}"
        )
    elif mode == "B":
        title = item.get("job_title", "Freelance Job")
        company = item.get("company_name") or "Unknown company"
        rate = item.get("rate_raw_text") or "Rate not stated"
        return (
            f"💼 *FREELANCE JOB* — Score: {score}/100\n"
            f"Platform: {platform}\n"
            f"Role: {title}\n"
            f"Company: {company}\n"
            f"Rate: {rate}\n"
            f"URL: {url}"
        )
    else:
        title = item.get("job_title", "Permanent Job")
        company = item.get("company_name") or "Unknown company"
        salary = item.get("salary_raw_text") or "Salary not stated"
        work_model = item.get("work_model", "unknown")
        return (
            f"🏢 *PERMANENT ROLE* — Score: {score}/100\n"
            f"Platform: {platform}\n"
            f"Role: {title}\n"
            f"Company: {company}\n"
            f"Salary: {salary}\n"
            f"Work Model: {work_model}\n"
            f"URL: {url}"
        )


async def send_telegram_alert(item: dict) -> bool:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_ALERT_CHAT_ID")

    if not bot_token or not chat_id:
        logger.debug("[notifier] Telegram bot not configured — skipping alert")
        return False

    try:
        import httpx
        message = _format_lead_alert(item)
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                logger.info(f"[notifier] Telegram alert sent (score={item.get('composite_score')})")
                return True
            else:
                logger.warning(f"[notifier] Telegram returned {resp.status_code}: {resp.text[:200]}")
                return False
    except Exception as e:
        logger.error(f"[notifier] Telegram alert failed: {e}")
        return False


async def notify_if_worthy(item: dict) -> None:
    threshold = int(os.getenv("ALERT_SCORE_THRESHOLD", "70"))
    score = item.get("composite_score", 0)
    if score >= threshold:
        await send_telegram_alert(item)
