"""Async client for the Guardian Content API."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import aiohttp

from .exceptions import GuardianApiError, GuardianAuthError, GuardianRateLimitError
from .models import Gallery, Photo

_LOGGER = logging.getLogger(__name__)

GUARDIAN_API_BASE = "https://content.guardianapis.com"
POTD_TAG = "news/series/ten-best-photographs-of-the-day"


class GuardianContentClient:
    """Async client for the Guardian Content API.

    Accepts an injected aiohttp.ClientSession for integration
    with Home Assistant's managed session lifecycle.
    """

    def __init__(self, api_key: str, session: aiohttp.ClientSession) -> None:
        """Initialize the client."""
        self._api_key = api_key
        self._session = session

    async def async_get_latest_gallery(self) -> Gallery:
        """Fetch the most recent Photos of the Day gallery."""
        params: dict[str, str] = {
            "api-key": self._api_key,
            "tag": POTD_TAG,
            "show-elements": "image",
            "show-fields": "headline,trailText,byline,thumbnail",
            "show-blocks": "all",
            "page-size": "1",
            "order-by": "newest",
            "format": "json",
        }

        data = await self._request("/search", params)
        results = data.get("response", {}).get("results", [])
        if not results:
            raise GuardianApiError("No Photos of the Day gallery found")

        return self._parse_gallery(results[0])

    async def async_validate_api_key(self) -> bool:
        """Validate the API key by making a minimal request."""
        params: dict[str, str] = {
            "api-key": self._api_key,
            "page-size": "1",
            "format": "json",
        }
        await self._request("/search", params)
        return True

    async def _request(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        """Make a request to the Guardian API."""
        url = f"{GUARDIAN_API_BASE}{path}"
        try:
            async with self._session.get(url, params=params) as response:
                if response.status == 401:
                    raise GuardianAuthError("Invalid API key")
                if response.status == 429:
                    raise GuardianRateLimitError("API rate limit exceeded")
                if response.status != 200:
                    raise GuardianApiError(
                        f"Guardian API returned status {response.status}"
                    )
                result: dict[str, Any] = await response.json()
                return result
        except aiohttp.ClientError as err:
            raise GuardianApiError(f"Error connecting to Guardian API: {err}") from err

    def _parse_gallery(self, content: dict[str, Any]) -> Gallery:
        """Parse a gallery content item from the API response."""
        gallery_id = content.get("id", "")
        title = content.get("webTitle", "")
        url = content.get("webUrl", "")
        published_str = content.get("webPublicationDate", "")

        try:
            published = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            published = datetime.now(tz=UTC)

        photos = self._parse_photos_from_blocks(content)
        return Gallery(
            gallery_id=gallery_id,
            title=title,
            url=url,
            published=published,
            photos=tuple(photos),
        )

    def _parse_photos_from_blocks(self, content: dict[str, Any]) -> list[Photo]:
        """Extract photos from the blocks structure of a gallery."""
        photos: list[Photo] = []
        blocks = content.get("blocks", {})
        body_blocks = blocks.get("body", [])

        for block in body_blocks:
            elements = block.get("elements", [])
            for element in elements:
                if element.get("type") != "image":
                    continue

                assets = element.get("assets", [])
                if not assets:
                    continue

                best_asset = self._select_best_asset(assets)
                if not best_asset:
                    continue

                image_url = best_asset.get("file", "")
                if not image_url:
                    continue

                width = best_asset.get("typeData", {}).get("width", 0)
                height = best_asset.get("typeData", {}).get("height", 0)

                try:
                    width = int(width)
                    height = int(height)
                except (ValueError, TypeError):
                    width = 0
                    height = 0

                title = self._extract_block_title(block)
                description = self._extract_block_description(block)
                credit = element.get("imageTypeData", {}).get("credit", "")
                if not credit:
                    credit = best_asset.get("typeData", {}).get("credit", "")

                photos.append(
                    Photo(
                        title=title,
                        description=description,
                        credit=credit,
                        image_url=image_url,
                        source_width=width,
                        source_height=height,
                    )
                )

        return photos

    def _select_best_asset(self, assets: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Select the highest resolution image asset."""
        best: dict[str, Any] | None = None
        best_width = 0
        for asset in assets:
            type_data = asset.get("typeData", {})
            try:
                width = int(type_data.get("width", 0))
            except (ValueError, TypeError):
                width = 0
            if width > best_width:
                best_width = width
                best = asset
        return best

    def _extract_block_title(self, block: dict[str, Any]) -> str:
        """Extract the title/heading from a block."""
        title = block.get("title", "")
        if title:
            return str(title)

        body_html = block.get("bodyTextSummary", "")
        if body_html:
            return str(body_html).split("\n")[0].strip()

        return ""

    def _extract_block_description(self, block: dict[str, Any]) -> str:
        """Extract the description text from a block."""
        summary = block.get("bodyTextSummary", "")
        if summary:
            return str(summary).strip()

        body_html = block.get("bodyHtml", "")
        if body_html:
            import re

            clean = re.sub(r"<[^>]+>", "", str(body_html))
            return clean.strip()

        return ""
