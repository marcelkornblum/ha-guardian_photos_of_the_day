"""Async client for Guardian Photos of the Day via RSS feed and HTML scraping."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from html import unescape
from xml.etree import ElementTree

import aiohttp

from .exceptions import GuardianApiError
from .models import Gallery, Photo

_LOGGER = logging.getLogger(__name__)

POTD_RSS_URL = "https://www.theguardian.com/news/series/ten-best-photographs-of-the-day/rss"
GUARDIAN_BASE = "https://www.theguardian.com"
GALLERY_PATH_PATTERN = re.compile(r"/news/gallery/\d{4}/")


class GuardianContentClient:
    """Async client that fetches Guardian Photos of the Day via RSS + HTML scraping."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Initialize the client."""
        self._session = session

    async def async_get_latest_gallery(self) -> Gallery:
        """Fetch the most recent Photos of the Day gallery."""
        rss_xml = await self._fetch_text(POTD_RSS_URL)
        gallery_url, gallery_title, published = self._parse_rss_latest(rss_xml)
        gallery_html = await self._fetch_text(gallery_url)
        photos = self._parse_gallery_html(gallery_html)

        return Gallery(
            gallery_id=gallery_url.replace(GUARDIAN_BASE + "/", ""),
            title=gallery_title,
            url=gallery_url,
            published=published,
            photos=tuple(photos),
        )

    async def async_validate_connection(self) -> bool:
        """Validate we can reach the Guardian RSS feed."""
        await self._fetch_text(POTD_RSS_URL)
        return True

    async def _fetch_text(self, url: str) -> str:
        """Fetch a URL and return the response text."""
        try:
            async with self._session.get(url) as response:
                if response.status != 200:
                    raise GuardianApiError(f"Guardian returned status {response.status} for {url}")
                return await response.text()
        except aiohttp.ClientError as err:
            raise GuardianApiError(f"Error connecting to Guardian: {err}") from err

    def _parse_rss_latest(self, rss_xml: str) -> tuple[str, str, datetime]:
        """Parse the RSS feed and return (url, title, published) for the latest gallery."""
        try:
            root = ElementTree.fromstring(rss_xml)  # noqa: S314
        except ElementTree.ParseError as err:
            raise GuardianApiError(f"Failed to parse RSS feed: {err}") from err

        ns = {"dc": "http://purl.org/dc/elements/1.1/"}
        for item in root.iter("item"):
            link_el = item.find("link")
            if link_el is None or not link_el.text:
                continue
            link = link_el.text.strip()
            if not GALLERY_PATH_PATTERN.search(link):
                continue

            title_el = item.find("title")
            title = title_el.text.strip() if title_el is not None and title_el.text else ""

            date_el = item.find("dc:date", ns)
            published = datetime.now(tz=UTC)
            if date_el is not None and date_el.text:
                try:
                    published = datetime.fromisoformat(date_el.text.strip())
                except ValueError:
                    pass

            return link, title, published

        raise GuardianApiError("No Photos of the Day gallery found in RSS feed")

    def _parse_gallery_html(self, html: str) -> list[Photo]:
        """Extract photos from a Guardian gallery HTML page."""
        photos: list[Photo] = []
        figure_pattern = re.compile(r"<figure[^>]*>(.*?)</figure>", re.DOTALL)

        for figure_match in figure_pattern.finditer(html):
            figure_html = figure_match.group(1)

            image_url = self._extract_image_url(figure_html)
            if not image_url:
                continue

            alt = self._extract_alt_text(figure_html)
            caption_html = self._extract_figcaption(figure_html)
            title = self._extract_title_from_caption(caption_html, alt)
            description = self._extract_description_from_caption(caption_html)
            credit = self._extract_credit_from_caption(caption_html)

            source_width, source_height = self._extract_master_dimensions(image_url)
            photos.append(
                Photo(
                    title=title,
                    description=description,
                    credit=credit,
                    image_url=image_url,
                    source_width=source_width,
                    source_height=source_height,
                )
            )

        return photos

    def _extract_image_url(self, figure_html: str) -> str:
        """Extract the best image URL from a figure element."""
        source_urls = re.findall(r'<source\s+srcSet="([^"]+)"', figure_html, re.IGNORECASE)
        if source_urls:
            return self._best_source_url(source_urls)

        srcset_match = re.search(r'srcset="([^"]+)"', figure_html, re.IGNORECASE)
        if srcset_match:
            return self._best_srcset_url(srcset_match.group(1))

        src_match = re.search(r'<img[^>]+src="([^"]+)"', figure_html)
        if src_match:
            return unescape(src_match.group(1))

        return ""

    def _best_source_url(self, raw_urls: list[str]) -> str:
        """Pick the highest-resolution URL from <source srcSet> elements."""
        best_url = ""
        best_effective = 0
        for raw_url in raw_urls:
            url = unescape(raw_url)
            width_match = re.search(r"[?&]width=(\d+)", url)
            dpr_match = re.search(r"[?&]dpr=(\d+)", url)
            width = int(width_match.group(1)) if width_match else 0
            dpr = int(dpr_match.group(1)) if dpr_match else 1
            effective = width * dpr
            if effective > best_effective:
                best_effective = effective
                best_url = url
        return best_url

    def _extract_master_dimensions(self, image_url: str) -> tuple[int, int]:
        """Extract master width and height from Guardian image URL path."""
        match = re.search(r"/\d+_\d+_(\d+)_(\d+)/master/", image_url)
        if match:
            return int(match.group(1)), int(match.group(2))
        return 0, 0

    def _best_srcset_url(self, srcset: str) -> str:
        """Pick the widest image from a srcset attribute."""
        best_url = ""
        best_width = 0
        for entry in srcset.split(","):
            entry = entry.strip()
            parts = entry.rsplit(None, 1)
            if len(parts) == 2:
                url, descriptor = parts
                width_match = re.match(r"(\d+)w", descriptor)
                if width_match:
                    w = int(width_match.group(1))
                    if w > best_width:
                        best_width = w
                        best_url = url
            elif parts:
                best_url = best_url or parts[0]
        return unescape(best_url)

    def _extract_alt_text(self, figure_html: str) -> str:
        """Extract alt text from images in a figure."""
        match = re.search(r'alt="([^"]*)"', figure_html)
        return unescape(match.group(1)).strip() if match else ""

    def _extract_figcaption(self, figure_html: str) -> str:
        """Extract figcaption content from a figure."""
        match = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", figure_html, re.DOTALL)
        return match.group(1) if match else ""

    def _extract_title_from_caption(self, caption_html: str, alt: str) -> str:
        """Extract the location/title from a figcaption's h2 or from alt text."""
        h2_match = re.search(r"<h2[^>]*>(.*?)</h2>", caption_html, re.DOTALL)
        if h2_match:
            return unescape(re.sub(r"<[^>]+>", "", h2_match.group(1))).strip()

        if alt:
            return alt

        return ""

    def _extract_description_from_caption(self, caption_html: str) -> str:
        """Extract the description text from a figcaption (text between h2 and small)."""
        text = re.sub(r"<h2[^>]*>.*?</h2>", "", caption_html, flags=re.DOTALL)
        text = re.sub(r"<small[^>]*>.*?</small>", "", text, flags=re.DOTALL)
        text = re.sub(r"<div[^>]*>.*?</div>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", "", text)
        return unescape(text).strip()

    def _extract_credit_from_caption(self, caption_html: str) -> str:
        """Extract the credit from a figcaption's small element."""
        match = re.search(r"<small[^>]*>(.*?)</small>", caption_html, re.DOTALL)
        if match:
            credit = re.sub(r"<[^>]+>", "", match.group(1))
            credit = unescape(credit).strip()
            credit = re.sub(r"^Photograph:\s*", "", credit)
            return credit
        return ""
