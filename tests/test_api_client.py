"""Tests for the Guardian Photos of the Day client."""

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
)

from .conftest import MOCK_GALLERY_HTML, MOCK_RSS_XML


def _mock_session(responses: list[tuple[int, str]]) -> MagicMock:
    """Create a mock aiohttp session that returns the given responses in order."""
    call_idx = 0

    @asynccontextmanager
    async def _get(url: str, **kwargs: Any):
        nonlocal call_idx
        status, text = responses[call_idx]
        call_idx += 1
        resp = MagicMock()
        resp.status = status
        resp.text = AsyncMock(return_value=text)
        yield resp

    session = MagicMock()
    session.get = _get
    return session


async def test_validate_connection_success(hass: HomeAssistant) -> None:
    """Test successful connection validation."""
    session = _mock_session([(200, MOCK_RSS_XML)])
    client = GuardianContentClient(session=session)
    result = await client.async_validate_connection()
    assert result is True


async def test_validate_connection_failure(hass: HomeAssistant) -> None:
    """Test connection validation with server error."""
    session = _mock_session([(500, "")])
    client = GuardianContentClient(session=session)
    with pytest.raises(GuardianApiError, match="status 500"):
        await client.async_validate_connection()


async def test_get_latest_gallery_success(hass: HomeAssistant) -> None:
    """Test successful gallery fetch via RSS + HTML scraping."""
    session = _mock_session([(200, MOCK_RSS_XML), (200, MOCK_GALLERY_HTML)])
    client = GuardianContentClient(session=session)
    gallery = await client.async_get_latest_gallery()
    assert "photos of the day" in gallery.title.lower()
    assert gallery.url == "https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery"
    assert len(gallery.photos) == 2
    assert gallery.photos[0].title == "Kannur, India"
    assert gallery.photos[0].credit == "CK Thanseer/Reuters"
    assert gallery.photos[1].title == "Seville, Spain"


async def test_get_latest_gallery_rss_no_gallery(hass: HomeAssistant) -> None:
    """Test gallery fetch when RSS has no gallery links."""
    rss = (
        '<?xml version="1.0"?>'
        '<rss xmlns:dc="http://purl.org/dc/elements/1.1/" version="2.0">'
        "<channel><item>"
        "<title>Article</title>"
        "<link>https://www.theguardian.com/news/2026/apr/03/article</link>"
        "<dc:date>2026-04-03T10:00:00Z</dc:date>"
        "</item></channel></rss>"
    )
    session = _mock_session([(200, rss)])
    client = GuardianContentClient(session=session)
    with pytest.raises(GuardianApiError, match="No Photos of the Day"):
        await client.async_get_latest_gallery()


async def test_get_latest_gallery_rss_parse_error(hass: HomeAssistant) -> None:
    """Test gallery fetch with invalid RSS XML."""
    session = _mock_session([(200, "not xml at all <<<")])
    client = GuardianContentClient(session=session)
    with pytest.raises(GuardianApiError, match="Failed to parse RSS"):
        await client.async_get_latest_gallery()


async def test_get_latest_gallery_server_error(hass: HomeAssistant) -> None:
    """Test gallery fetch with server error on RSS."""
    session = _mock_session([(500, "")])
    client = GuardianContentClient(session=session)
    with pytest.raises(GuardianApiError, match="status 500"):
        await client.async_get_latest_gallery()


async def test_connection_error(hass: HomeAssistant) -> None:
    """Test connection error raises GuardianApiError."""
    import aiohttp

    cm = MagicMock()
    cm.__aenter__ = AsyncMock(side_effect=aiohttp.ClientError("Connection failed"))
    cm.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.get = MagicMock(return_value=cm)
    client = GuardianContentClient(session=session)
    with pytest.raises(GuardianApiError, match="Error connecting"):
        await client.async_validate_connection()


async def test_parse_gallery_html_extracts_photos(hass: HomeAssistant) -> None:
    """Test HTML parsing extracts photos with correct data."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    photos = client._parse_gallery_html(MOCK_GALLERY_HTML)
    assert len(photos) == 2

    assert photos[0].title == "Kannur, India"
    assert "jumps through a fire" in photos[0].description
    assert photos[0].credit == "CK Thanseer/Reuters"
    assert "dpr=2" in photos[0].image_url
    assert photos[0].source_width == 4806
    assert photos[0].source_height == 3204

    assert photos[1].title == "Seville, Spain"
    assert "statue" in photos[1].description
    assert "Cadenas" in photos[1].credit
    assert photos[1].source_width == 4698


async def test_parse_gallery_html_no_figures(hass: HomeAssistant) -> None:
    """Test HTML parsing with no figures returns empty list."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    photos = client._parse_gallery_html("<html><body><p>No photos here</p></body></html>")
    assert len(photos) == 0


async def test_parse_gallery_html_figure_without_image(hass: HomeAssistant) -> None:
    """Test figures without images are skipped."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    html = "<html><body><figure><figcaption><h2>Title</h2>Desc</figcaption></figure></body></html>"
    photos = client._parse_gallery_html(html)
    assert len(photos) == 0


async def test_extract_title_from_caption_h2(hass: HomeAssistant) -> None:
    """Test title extraction from h2 in caption."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._extract_title_from_caption("<h2>London, UK</h2>Description", "") == "London, UK"


async def test_extract_title_from_caption_alt_fallback(hass: HomeAssistant) -> None:
    """Test title falls back to alt text when no h2."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._extract_title_from_caption("Just description", "A cat on a wall") == "A cat on a wall"


async def test_extract_title_from_caption_empty(hass: HomeAssistant) -> None:
    """Test title extraction returns empty when no h2 and no alt."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._extract_title_from_caption("", "") == ""


async def test_extract_description_from_caption(hass: HomeAssistant) -> None:
    """Test description extraction strips h2, small, and div tags."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    caption = '<h2>London</h2>A nice day in the park.<small>Photograph: Test</small><div class="x"></div>'
    assert client._extract_description_from_caption(caption) == "A nice day in the park."


async def test_extract_credit_from_caption(hass: HomeAssistant) -> None:
    """Test credit extraction from small tag."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._extract_credit_from_caption("<small>Photograph: Test/Agency</small>") == "Test/Agency"
    assert client._extract_credit_from_caption("<small>Just Credit</small>") == "Just Credit"
    assert client._extract_credit_from_caption("No small tag") == ""


async def test_best_srcset_url(hass: HomeAssistant) -> None:
    """Test srcset URL selection picks the widest image."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    srcset = "https://img.com/small.jpg 465w, https://img.com/large.jpg 1920w, https://img.com/med.jpg 700w"
    assert client._best_srcset_url(srcset) == "https://img.com/large.jpg"


async def test_best_srcset_url_single(hass: HomeAssistant) -> None:
    """Test srcset with single entry."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._best_srcset_url("https://img.com/only.jpg 700w") == "https://img.com/only.jpg"


async def test_rss_skips_non_gallery_items(hass: HomeAssistant) -> None:
    """Test RSS parser skips items that aren't gallery URLs."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    url, title, published = client._parse_rss_latest(MOCK_RSS_XML)
    assert "/gallery/" in url
    assert url.endswith("test-gallery")


async def test_rss_parse_date(hass: HomeAssistant) -> None:
    """Test RSS parser extracts the publication date."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    _, _, published = client._parse_rss_latest(MOCK_RSS_XML)
    assert published.year == 2026
    assert published.month == 4


async def test_best_source_url(hass: HomeAssistant) -> None:
    """Test source URL selection picks the highest effective resolution."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    urls = [
        "https://img.com/photo.jpg?width=1020&amp;dpr=2&amp;s=none",
        "https://img.com/photo.jpg?width=1020&amp;dpr=1&amp;s=none",
        "https://img.com/photo.jpg?width=480&amp;dpr=2&amp;s=none",
        "https://img.com/photo.jpg?width=480&amp;dpr=1&amp;s=none",
    ]
    result = client._best_source_url(urls)
    assert "width=1020" in result
    assert "dpr=2" in result


async def test_extract_master_dimensions(hass: HomeAssistant) -> None:
    """Test master dimension extraction from Guardian image URL path."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    url = "https://i.guim.co.uk/img/media/abc123/0_0_4806_3204/master/4806.jpg?width=1020"
    assert client._extract_master_dimensions(url) == (4806, 3204)
    assert client._extract_master_dimensions("https://img.com/photo.jpg") == (0, 0)


async def test_photo_equality() -> None:
    """Test Photo equality is based on image_url."""
    from custom_components.guardian_potd.guardian_api.models import Photo

    p1 = Photo(title="A", description="B", credit="C", image_url="http://img.jpg", source_width=0, source_height=0)
    p2 = Photo(title="X", description="Y", credit="Z", image_url="http://img.jpg", source_width=0, source_height=0)
    p3 = Photo(title="A", description="B", credit="C", image_url="http://other.jpg", source_width=0, source_height=0)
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

    p1 = Photo(title="A", description="B", credit="C", image_url="http://img.jpg", source_width=0, source_height=0)
    p2 = Photo(title="X", description="Y", credit="Z", image_url="http://img.jpg", source_width=0, source_height=0)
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


async def test_extract_image_url_from_src(hass: HomeAssistant) -> None:
    """Test image URL extraction from src attribute when no srcset."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    html = '<img src="https://img.com/photo.jpg" alt="test">'
    assert client._extract_image_url(html) == "https://img.com/photo.jpg"


async def test_extract_alt_text(hass: HomeAssistant) -> None:
    """Test alt text extraction."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    assert client._extract_alt_text('<img alt="A sunset over the sea">') == "A sunset over the sea"
    assert client._extract_alt_text('<img src="x.jpg">') == ""


async def test_html_entity_decoding(hass: HomeAssistant) -> None:
    """Test that HTML entities in captions are properly decoded."""
    session = MagicMock()
    client = GuardianContentClient(session=session)
    caption = "<h2>S&atilde;o Paulo, Brazil</h2>A caf&eacute; scene."
    assert client._extract_title_from_caption(caption, "") == "S\u00e3o Paulo, Brazil"
    assert client._extract_description_from_caption(caption) == "A caf\u00e9 scene."
