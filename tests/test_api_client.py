"""Tests for the Guardian Content API client."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant

from custom_components.guardian_potd.guardian_api.client import (
    GuardianContentClient,
)
from custom_components.guardian_potd.guardian_api.exceptions import (
    GuardianApiError,
    GuardianAuthError,
    GuardianRateLimitError,
)

from .conftest import mock_api_response


def _mock_response(status: int = 200, json_data: dict[str, Any] | None = None) -> MagicMock:
    """Create a mock aiohttp response context manager."""
    resp = MagicMock()
    resp.status = status
    resp.json = AsyncMock(return_value=json_data or {})

    @asynccontextmanager
    async def _get(*args: Any, **kwargs: Any):
        yield resp

    return _get


async def test_validate_api_key_success(hass: HomeAssistant) -> None:
    """Test successful API key validation."""
    session = MagicMock()
    session.get = _mock_response(200, {"response": {"status": "ok", "total": 0, "results": []}})
    client = GuardianContentClient(api_key="test-key", session=session)
    result = await client.async_validate_api_key()
    assert result is True


async def test_validate_api_key_invalid(hass: HomeAssistant) -> None:
    """Test invalid API key raises GuardianAuthError."""
    session = MagicMock()
    session.get = _mock_response(401)
    client = GuardianContentClient(api_key="test-key", session=session)
    with pytest.raises(GuardianAuthError):
        await client.async_validate_api_key()


async def test_validate_api_key_rate_limited(hass: HomeAssistant) -> None:
    """Test rate limited response raises GuardianRateLimitError."""
    session = MagicMock()
    session.get = _mock_response(429)
    client = GuardianContentClient(api_key="test-key", session=session)
    with pytest.raises(GuardianRateLimitError):
        await client.async_validate_api_key()


async def test_get_latest_gallery_success(hass: HomeAssistant) -> None:
    """Test successful gallery fetch."""
    session = MagicMock()
    session.get = _mock_response(200, mock_api_response())
    client = GuardianContentClient(api_key="test-key", session=session)
    gallery = await client.async_get_latest_gallery()
    assert gallery.title == "Cricket, selfies and Good Friday ceremonies: photos of the day – Friday"
    assert len(gallery.photos) == 2
    assert gallery.photos[0].title == "Kannur, India"
    assert gallery.photos[0].credit == "CK Thanseer/Reuters"
    assert gallery.photos[0].source_width == 4806


async def test_get_latest_gallery_no_results(hass: HomeAssistant) -> None:
    """Test gallery fetch with no results."""
    session = MagicMock()
    session.get = _mock_response(200, {"response": {"status": "ok", "total": 0, "results": []}})
    client = GuardianContentClient(api_key="test-key", session=session)
    with pytest.raises(GuardianApiError, match="No Photos of the Day"):
        await client.async_get_latest_gallery()


async def test_get_latest_gallery_server_error(hass: HomeAssistant) -> None:
    """Test gallery fetch with server error."""
    session = MagicMock()
    session.get = _mock_response(500)
    client = GuardianContentClient(api_key="test-key", session=session)
    with pytest.raises(GuardianApiError, match="status 500"):
        await client.async_get_latest_gallery()


async def test_select_best_asset(hass: HomeAssistant) -> None:
    """Test that the highest resolution asset is selected."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    assets = [
        {"file": "small.jpg", "typeData": {"width": 500, "height": 333}},
        {"file": "large.jpg", "typeData": {"width": 4000, "height": 2667}},
        {"file": "medium.jpg", "typeData": {"width": 1000, "height": 667}},
    ]
    best = client._select_best_asset(assets)
    assert best is not None
    assert best["file"] == "large.jpg"


async def test_parse_photos_handles_missing_elements(hass: HomeAssistant) -> None:
    """Test that blocks without image elements are skipped."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "blocks": {
            "body": [
                {
                    "title": "No images here",
                    "elements": [{"type": "text"}],
                },
            ]
        }
    }
    photos = client._parse_photos_from_blocks(content)
    assert len(photos) == 0


async def test_connection_error(hass: HomeAssistant) -> None:
    """Test connection error raises GuardianApiError."""
    import aiohttp

    cm = MagicMock()
    cm.__aenter__ = AsyncMock(side_effect=aiohttp.ClientError("Connection failed"))
    cm.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.get = MagicMock(return_value=cm)
    client = GuardianContentClient(api_key="test-key", session=session)
    with pytest.raises(GuardianApiError, match="Error connecting"):
        await client.async_validate_api_key()


async def test_select_best_asset_empty(hass: HomeAssistant) -> None:
    """Test selecting best asset from empty list returns None."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    assert client._select_best_asset([]) is None


async def test_select_best_asset_invalid_width(hass: HomeAssistant) -> None:
    """Test selecting best asset with invalid width."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    assets = [
        {"file": "test.jpg", "typeData": {"width": "not-a-number", "height": 333}},
    ]
    best = client._select_best_asset(assets)
    assert best is None


async def test_parse_gallery_bad_date(hass: HomeAssistant) -> None:
    """Test parsing gallery with invalid publication date."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "id": "test",
        "webTitle": "Test",
        "webUrl": "https://example.com",
        "webPublicationDate": "not-a-date",
        "blocks": {"body": []},
    }
    gallery = client._parse_gallery(content)
    assert gallery.title == "Test"
    assert gallery.published is not None


async def test_extract_block_title_fallback(hass: HomeAssistant) -> None:
    """Test block title extraction falls back to bodyTextSummary."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    assert client._extract_block_title({"bodyTextSummary": "Fallback title"}) == "Fallback title"
    assert client._extract_block_title({}) == ""


async def test_extract_block_description_fallback(hass: HomeAssistant) -> None:
    """Test block description extraction with bodyHtml fallback."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    assert client._extract_block_description({"bodyHtml": "<p>HTML text</p>"}) == "HTML text"
    assert client._extract_block_description({}) == ""


async def test_photo_equality() -> None:
    """Test Photo equality is based on image_url."""
    from custom_components.guardian_potd.guardian_api.models import Photo

    p1 = Photo(title="A", description="B", credit="C", image_url="http://img.jpg", source_width=100, source_height=100)
    p2 = Photo(title="X", description="Y", credit="Z", image_url="http://img.jpg", source_width=200, source_height=200)
    p3 = Photo(
        title="A", description="B", credit="C", image_url="http://other.jpg", source_width=100, source_height=100
    )
    assert p1 == p2
    assert p1 != p3
    assert p1 != "not a photo"


async def test_gallery_equality() -> None:
    """Test Gallery equality is based on gallery_id."""
    from datetime import UTC, datetime

    from custom_components.guardian_potd.guardian_api.models import Gallery

    g1 = Gallery(gallery_id="abc", title="A", url="http://a", published=datetime(2026, 1, 1, tzinfo=UTC), photos=())
    g2 = Gallery(gallery_id="abc", title="B", url="http://b", published=datetime(2026, 2, 2, tzinfo=UTC), photos=())
    g3 = Gallery(gallery_id="xyz", title="A", url="http://a", published=datetime(2026, 1, 1, tzinfo=UTC), photos=())
    assert g1 == g2
    assert g1 != g3
    assert g1 != "not a gallery"


async def test_photo_hash() -> None:
    """Test Photo hash is based on image_url."""
    from custom_components.guardian_potd.guardian_api.models import Photo

    p1 = Photo(title="A", description="B", credit="C", image_url="http://img.jpg", source_width=100, source_height=100)
    p2 = Photo(title="X", description="Y", credit="Z", image_url="http://img.jpg", source_width=200, source_height=200)
    assert hash(p1) == hash(p2)
    assert {p1, p2} == {p1}


async def test_gallery_hash() -> None:
    """Test Gallery hash is based on gallery_id."""
    from datetime import UTC, datetime

    from custom_components.guardian_potd.guardian_api.models import Gallery

    g1 = Gallery(gallery_id="abc", title="A", url="http://a", published=datetime(2026, 1, 1, tzinfo=UTC), photos=())
    g2 = Gallery(gallery_id="abc", title="B", url="http://b", published=datetime(2026, 2, 2, tzinfo=UTC), photos=())
    assert hash(g1) == hash(g2)
    assert {g1, g2} == {g1}


async def test_parse_photos_skips_non_image_elements(hass: HomeAssistant) -> None:
    """Test that non-image type elements are skipped during parsing."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "blocks": {
            "body": [
                {
                    "title": "Block with mixed elements",
                    "bodyTextSummary": "desc",
                    "elements": [
                        {"type": "text", "textTypeData": {"html": "<p>text</p>"}},
                        {
                            "type": "image",
                            "assets": [
                                {"file": "http://img.jpg", "typeData": {"width": 1000, "height": 667}},
                            ],
                            "imageTypeData": {"credit": "Test/Agency"},
                        },
                    ],
                },
            ]
        }
    }
    photos = client._parse_photos_from_blocks(content)
    assert len(photos) == 1
    assert photos[0].credit == "Test/Agency"


async def test_parse_photos_skips_empty_file_url(hass: HomeAssistant) -> None:
    """Test that elements with empty file URL are skipped."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "blocks": {
            "body": [
                {
                    "title": "Block",
                    "elements": [
                        {
                            "type": "image",
                            "assets": [
                                {"file": "", "typeData": {"width": 1000, "height": 667}},
                            ],
                            "imageTypeData": {"credit": "Test"},
                        },
                    ],
                },
            ]
        }
    }
    photos = client._parse_photos_from_blocks(content)
    assert len(photos) == 0


async def test_parse_photos_handles_zero_dimensions(hass: HomeAssistant) -> None:
    """Test that assets with unparseable width result in no photos (asset not selected)."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "blocks": {
            "body": [
                {
                    "title": "Block",
                    "elements": [
                        {
                            "type": "image",
                            "assets": [
                                {"file": "http://img.jpg", "typeData": {"width": "bad", "height": "bad"}},
                            ],
                            "imageTypeData": {"credit": "Test"},
                        },
                    ],
                },
            ]
        }
    }
    photos = client._parse_photos_from_blocks(content)
    # Asset with unparseable width gets width=0 in _select_best_asset,
    # so no asset is selected and the photo is skipped
    assert len(photos) == 0


async def test_parse_photos_credit_fallback_to_asset(hass: HomeAssistant) -> None:
    """Test credit falls back to asset typeData when imageTypeData has no credit."""
    session = MagicMock()
    client = GuardianContentClient(api_key="test-key", session=session)
    content = {
        "blocks": {
            "body": [
                {
                    "title": "Block",
                    "elements": [
                        {
                            "type": "image",
                            "assets": [
                                {
                                    "file": "http://img.jpg",
                                    "typeData": {"width": 1000, "height": 667, "credit": "Asset Credit"},
                                },
                            ],
                            "imageTypeData": {},
                        },
                    ],
                },
            ]
        }
    }
    photos = client._parse_photos_from_blocks(content)
    assert len(photos) == 1
    assert photos[0].credit == "Asset Credit"
