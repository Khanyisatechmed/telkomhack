import asyncio
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.services.sla import tick
from app.services.legacy import load_patterns
from app.services import store


class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        """Setup periodic jobs"""

        # SLA monitoring - every 30 seconds
        self.scheduler.add_job(
            func=self._sla_tick,
            trigger=IntervalTrigger(seconds=30),
            id="sla_tick",
            name="SLA Monitoring"
        )

        # Legacy pattern refresh - every 5 minutes (stub)
        self.scheduler.add_job(
            func=self._refresh_patterns,
            trigger=IntervalTrigger(minutes=5),
            id="pattern_refresh",
            name="Legacy Pattern Refresh"
        )

        # Analytics summary update - every minute
        self.scheduler.add_job(
            func=self._update_analytics,
            trigger=IntervalTrigger(minutes=1),
            id="analytics_update",
            name="Analytics Update"
        )

    async def _sla_tick(self):
        """Process SLA monitoring"""
        try:
            tick()
        except Exception as e:
            print(f"SLA tick error: {e}")

    async def _refresh_patterns(self):
        """Refresh legacy patterns (stub for future enhancement)"""
        try:
            patterns = load_patterns()
            print(f"Pattern refresh: {len(patterns)} patterns active")
        except Exception as e:
            print(f"Pattern refresh error: {e}")

    async def _update_analytics(self):
        """Update analytics cache (stub)"""
        try:
            summary = store.get_analytics_summary()
            print(f"Analytics updated: {summary.incident_count} total incidents")
        except Exception as e:
            print(f"Analytics update error: {e}")

    def start(self):
        """Start the scheduler"""
        print("Starting background scheduler...")
        self.scheduler.start()

    def shutdown(self):
        """Shutdown the scheduler"""
        print("Shutting down scheduler...")
        self.scheduler.shutdown()


# Global scheduler instance
scheduler_service = SchedulerService()


def start_scheduler():
    """Start the scheduler service"""
    scheduler_service.start()


def stop_scheduler():
    """Stop the scheduler service"""
    scheduler_service.shutdown()
