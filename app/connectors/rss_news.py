from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import feedparser
import requests
from bs4 import BeautifulSoup
from dateutil import parser as dt_parser

from app.connectors.base import BaseConnector
from app.schemas import RawDocument


class RSSNewsConnector(BaseConnector):
    def __init__(self, feed_urls: list[str], timeout: int = 15) -> None:
        self.feed_urls = feed_urls
        self.timeout = timeout

    def fetch(self) -> list[RawDocument]:
        documents: list[RawDocument] = []
        for feed_url in self.feed_urls:
            parsed = feedparser.parse(feed_url)
            feed_title = parsed.feed.get('title', feed_url)
            for entry in parsed.entries:
                link = entry.get('link')
                title = entry.get('title', '')
                summary = entry.get('summary', '')
                text = self._extract_full_text(link) or self._html_to_text(summary)
                if not text.strip():
                    continue

                published_at = None
                for key in ('published', 'updated'):
                    if entry.get(key):
                        try:
                            published_at = dt_parser.parse(entry.get(key))
                            break
                        except Exception:
                            published_at = None

                external_id = entry.get('id') or hashlib.sha256(f'{feed_url}|{link}|{title}'.encode()).hexdigest()
                documents.append(
                    RawDocument(
                        source=feed_title,
                        source_type='rss',
                        external_id=external_id,
                        url=link,
                        title=title,
                        text=text,
                        published_at=published_at,
                        updated_at=published_at,
                        language='es',
                        metadata={'feed_url': feed_url, 'fetched_at': datetime.now(timezone.utc).isoformat()},
                    )
                )
        return documents

    def _extract_full_text(self, url: str | None) -> str:
        if not url:
            return ''
        try:
            resp = requests.get(url, timeout=self.timeout, headers={'User-Agent': 'Mozilla/5.0'})
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            paragraphs = [p.get_text(' ', strip=True) for p in soup.find_all('p')]
            return '\n'.join(p for p in paragraphs if p)
        except Exception:
            return ''

    @staticmethod
    def _html_to_text(raw_html: str) -> str:
        return BeautifulSoup(raw_html, 'html.parser').get_text(' ', strip=True)
