"""Background job scheduler using APScheduler."""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Create scheduler instance
scheduler_instance = AsyncIOScheduler()


async def polling_job():
    """Poll TMS for NDR events (fallback for missed webhooks)."""
    from app.jobs.polling import poll_ndr_events
    await poll_ndr_events()


async def reminder_job():
    """Check for conversations needing reminders or escalation."""
    from app.jobs.reminders import check_reminders
    await check_reminders()


class JobScheduler:
    """Background job manager."""
    
    def start_jobs(self):
        """Start all background jobs."""
        # Polling job - every 5 minutes
        scheduler_instance.add_job(
            polling_job,
            trigger=IntervalTrigger(minutes=settings.polling_interval_minutes),
            id='polling_job',
            name='Poll TMS for NDR events',
            replace_existing=True,
        )
        
        # Reminder job - every 5 minutes
        scheduler_instance.add_job(
            reminder_job,
            trigger=IntervalTrigger(minutes=settings.reminder_interval_minutes),
            id='reminder_job',
            name='Check for reminders and escalations',
            replace_existing=True,
        )
        
        scheduler_instance.start()
        logger.info(f"Started {len(scheduler_instance.get_jobs())} background jobs")
    
    def stop_jobs(self):
        """Stop all background jobs."""
        scheduler_instance.shutdown(wait=True)
        logger.info("Stopped all background jobs")


# Global instance
scheduler = JobScheduler()
