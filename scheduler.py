"""
Scheduler — runs every platform fetcher on its configured interval.
Each job calls fetch() → classifies → dispatches through the full pipeline.
"""
import os, asyncio
from loguru import logger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from storage.database import AsyncSessionLocal, init_db
from pipeline.classifier import classify as classify_post
from pipeline.dispatcher import dispatch

# ---------------------------------------------------------------------------
# Import all fetchers
# ---------------------------------------------------------------------------

# Mode A
from platforms.mode_a_client_leads.twitter_leads import TwitterLeadFetcher
from platforms.mode_a_client_leads.reddit_leads import RedditLeadFetcher
from platforms.mode_a_client_leads.telegram_leads import TelegramLeadFetcher
from platforms.mode_a_client_leads.indiehackers_leads import IndieHackersFetcher

# Mode B
from platforms.mode_b_freelance_jobs.remoteok_jobs import RemoteOKFetcher
from platforms.mode_b_freelance_jobs.hackernews_jobs import HackerNewsJobsFetcher
from platforms.mode_b_freelance_jobs.weworkremotely_jobs import WeWorkRemotelyFetcher
from platforms.mode_b_freelance_jobs.remotive_jobs import RemotiveFetcher
from platforms.mode_b_freelance_jobs.wellfound_jobs import WellfoundJobsFetcher
from platforms.mode_b_freelance_jobs.upwork_jobs import UpworkFetcher
from platforms.mode_b_freelance_jobs.freelancer_jobs import FreelancerFetcher
from platforms.mode_b_freelance_jobs.linkedin_jobs import LinkedInJobsFetcher

# Mode C
from platforms.mode_c_permanent_jobs.twitter_hiring import TwitterHiringFetcher
from platforms.mode_c_permanent_jobs.indeed_jobs import IndeedFetcher
from platforms.mode_c_permanent_jobs.linkedin_permanent import LinkedInPermanentFetcher
from platforms.mode_c_permanent_jobs.glassdoor_jobs import GlassdoorFetcher
from platforms.mode_c_permanent_jobs.wellfound_permanent import WellfoundPermanentFetcher
from platforms.mode_c_permanent_jobs.hackernews_permanent import HackerNewsPermanentFetcher
from platforms.mode_c_permanent_jobs.bayt_jobs import BaytFetcher
from platforms.mode_c_permanent_jobs.gulftalent_jobs import GulfTalentFetcher
from platforms.mode_c_permanent_jobs.naukri_jobs import NaukriFetcher
from platforms.mode_c_permanent_jobs.otta_jobs import OttaFetcher
from platforms.mode_c_permanent_jobs.dice_jobs import DiceFetcher


def _env_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except ValueError:
        return default


async def run_fetcher(fetcher_instance, pre_mode_hint: str = None):
    """Generic runner: fetch → classify → dispatch each post."""
    name = fetcher_instance.platform
    try:
        posts = fetcher_instance.safe_fetch()
        if not posts:
            return
        logger.info(f"[scheduler] {name}: processing {len(posts)} posts")
        async with AsyncSessionLocal() as session:
            saved = 0
            for post in posts:
                raw_text = post.get("raw_text", "")
                if not raw_text:
                    continue
                # Use hint if available (avoids unnecessary LLM calls for clearly-typed platforms)
                hint = post.get("pre_mode_hint") or pre_mode_hint
                if hint and hint not in ("MIXED", "?"):
                    classification = f"MODE_{hint}"
                else:
                    classification = classify_post(raw_text)
                if classification == "IRRELEVANT":
                    continue
                result = await dispatch(post, classification, session)
                if result:
                    saved += 1
            logger.info(f"[scheduler] {name}: saved {saved}/{len(posts)}")
    except Exception as e:
        logger.error(f"[scheduler] {name} runner failed: {e}")


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()

    # ---- Mode A intervals ----
    twitter_mins = _env_int("TWITTER_INTERVAL", 30)
    reddit_mins = _env_int("REDDIT_INTERVAL", 60)
    telegram_mins = _env_int("TELEGRAM_INTERVAL", 15)
    ih_mins = _env_int("INDIEHACKERS_INTERVAL", 120)

    scheduler.add_job(run_fetcher, "interval", minutes=twitter_mins,
                      args=[TwitterLeadFetcher()], id="twitter_leads")
    scheduler.add_job(run_fetcher, "interval", minutes=reddit_mins,
                      args=[RedditLeadFetcher()], id="reddit_leads")
    scheduler.add_job(run_fetcher, "interval", minutes=telegram_mins,
                      args=[TelegramLeadFetcher()], id="telegram_leads")
    scheduler.add_job(run_fetcher, "interval", minutes=ih_mins,
                      args=[IndieHackersFetcher()], id="indiehackers")

    # ---- Mode B intervals ----
    upwork_mins = _env_int("UPWORK_INTERVAL", 60)
    remoteok_mins = _env_int("REMOTEOK_INTERVAL", 60)
    hn_mins = _env_int("HACKERNEWS_INTERVAL", 360)
    linkedin_mins = _env_int("LINKEDIN_JOBS_INTERVAL", 240)

    scheduler.add_job(run_fetcher, "interval", minutes=upwork_mins,
                      args=[UpworkFetcher(), "B"], id="upwork")
    scheduler.add_job(run_fetcher, "interval", minutes=60,
                      args=[FreelancerFetcher(), "B"], id="freelancer")
    scheduler.add_job(run_fetcher, "interval", minutes=remoteok_mins,
                      args=[RemoteOKFetcher(), "B"], id="remoteok")
    scheduler.add_job(run_fetcher, "interval", minutes=60,
                      args=[WellfoundJobsFetcher(), "B"], id="wellfound_freelance")
    scheduler.add_job(run_fetcher, "interval", minutes=hn_mins,
                      args=[HackerNewsJobsFetcher()], id="hackernews_freelance")
    scheduler.add_job(run_fetcher, "interval", minutes=60,
                      args=[WeWorkRemotelyFetcher(), "B"], id="weworkremotely")
    scheduler.add_job(run_fetcher, "interval", minutes=60,
                      args=[RemotiveFetcher(), "B"], id="remotive")
    scheduler.add_job(run_fetcher, "interval", minutes=linkedin_mins,
                      args=[LinkedInJobsFetcher(), "B"], id="linkedin_jobs")

    # ---- Mode C intervals ----
    indeed_mins = _env_int("INDEED_INTERVAL", 240)
    glassdoor_mins = _env_int("GLASSDOOR_INTERVAL", 360)

    scheduler.add_job(run_fetcher, "interval", minutes=twitter_mins,
                      args=[TwitterHiringFetcher(), "C"], id="twitter_hiring")
    scheduler.add_job(run_fetcher, "interval", minutes=indeed_mins,
                      args=[IndeedFetcher(), "C"], id="indeed")
    scheduler.add_job(run_fetcher, "interval", minutes=linkedin_mins,
                      args=[LinkedInPermanentFetcher(), "C"], id="linkedin_permanent")
    scheduler.add_job(run_fetcher, "interval", minutes=glassdoor_mins,
                      args=[GlassdoorFetcher(), "C"], id="glassdoor")
    scheduler.add_job(run_fetcher, "interval", minutes=120,
                      args=[WellfoundPermanentFetcher(), "C"], id="wellfound_permanent")
    scheduler.add_job(run_fetcher, "interval", minutes=hn_mins,
                      args=[HackerNewsPermanentFetcher(), "C"], id="hackernews_permanent")
    scheduler.add_job(run_fetcher, "interval", minutes=120,
                      args=[BaytFetcher(), "C"], id="bayt")
    scheduler.add_job(run_fetcher, "interval", minutes=120,
                      args=[GulfTalentFetcher(), "C"], id="gulftalent")
    scheduler.add_job(run_fetcher, "interval", minutes=120,
                      args=[NaukriFetcher(), "C"], id="naukri")
    scheduler.add_job(run_fetcher, "interval", minutes=180,
                      args=[OttaFetcher(), "C"], id="otta")
    scheduler.add_job(run_fetcher, "interval", minutes=180,
                      args=[DiceFetcher(), "C"], id="dice")

    return scheduler
