from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler

from app.services.ingest_service import IngestService


service = IngestService()
scheduler = BlockingScheduler()


@scheduler.scheduled_job('interval', minutes=5)
def refresh_news() -> None:
    result = service.run()
    print({'job': 'refresh_news', **result})


if __name__ == '__main__':
    scheduler.start()
