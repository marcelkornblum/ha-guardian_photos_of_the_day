"""Shared test fixtures for Guardian Photos of the Day."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.guardian_potd.const import DOMAIN
from custom_components.guardian_potd.guardian_api.models import Gallery, Photo


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations for all tests."""


@pytest.fixture(autouse=True)
def _mock_client_session() -> Generator[MagicMock, None, None]:
    """Mock async_get_clientsession to avoid leaked aiohttp threads."""
    with (
        patch(
            "custom_components.guardian_potd.async_get_clientsession",
            return_value=MagicMock(),
        ) as mock_session,
        patch(
            "custom_components.guardian_potd.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
    ):
        yield mock_session


MOCK_PHOTOS = (
    Photo(
        title="Kannur, India",
        description=(
            "A performer dressed as a Hindu deity jumps through a fire as part of a ritual during Theyyam festival."
        ),
        credit="CK Thanseer/Reuters",
        image_url="https://i.guim.co.uk/img/media/photo1hash/0_0_4806_3204/master/4806.jpg?width=1020&dpr=2&s=none&crop=none",
        source_width=4806,
        source_height=3204,
    ),
    Photo(
        title="Seville, Spain",
        description="Penitents stand in front of the statue of the Virgin of La Esperanza de Triana.",
        credit="Ra\u00fal Caro Cadenas/EPA",
        image_url="https://i.guim.co.uk/img/media/photo2hash/0_0_4698_3132/master/4698.jpg?width=1020&dpr=2&s=none&crop=none",
        source_width=4698,
        source_height=3132,
    ),
    Photo(
        title="Raipur, India",
        description="People play cricket under a bridge.",
        credit="Shammi Mehra/AFP/Getty Images",
        image_url="https://i.guim.co.uk/img/media/photo3hash/0_0_4693_3129/master/4693.jpg?width=1020&dpr=2&s=none&crop=none",
        source_width=4693,
        source_height=3129,
    ),
)

MOCK_GALLERY = Gallery(
    gallery_id="news/gallery/2026/apr/03/test-gallery",
    title="Cricket, selfies and Good Friday ceremonies: photos of the day \u2013 Friday",
    url="https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery",
    published=datetime(2026, 4, 3, 15, 17, 0, tzinfo=UTC),
    photos=MOCK_PHOTOS,
)


MOCK_RSS_XML = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<rss xmlns:dc="http://purl.org/dc/elements/1.1/" version="2.0">'
    "<channel>"
    "<title>Photos of the day | The Guardian</title>"
    "<item>"
    "<title>Cricket, selfies and Good Friday ceremonies: photos of the day</title>"
    "<link>https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery</link>"
    "<dc:date>2026-04-03T15:17:00Z</dc:date>"
    "</item>"
    "<item>"
    "<title>Not a gallery article</title>"
    "<link>https://www.theguardian.com/news/2026/apr/03/some-article</link>"
    "<dc:date>2026-04-03T10:00:00Z</dc:date>"
    "</item>"
    "</channel>"
    "</rss>"
)


MOCK_GALLERY_HTML = (
    "<!doctype html><html><body>"
    '<figure class="gallery-image">'
    "<picture>"
    '<source srcSet="https://i.guim.co.uk/img/media/photo1hash/0_0_4806_3204/master/4806.jpg'
    '?width=1020&amp;dpr=2&amp;s=none&amp;crop=none"'
    ' media="(min-width: 980px) and (-webkit-min-device-pixel-ratio: 1.25)"/>'
    '<source srcSet="https://i.guim.co.uk/img/media/photo1hash/0_0_4806_3204/master/4806.jpg'
    '?width=1020&amp;dpr=1&amp;s=none&amp;crop=none"'
    ' media="(min-width: 980px)"/>'
    '<source srcSet="https://i.guim.co.uk/img/media/photo1hash/0_0_4806_3204/master/4806.jpg'
    '?width=480&amp;dpr=1&amp;s=none&amp;crop=none"'
    ' media="(min-width: 320px)"/>'
    '<img alt="A man on flaming hot coals"'
    ' src="https://i.guim.co.uk/img/media/photo1hash/0_0_4806_3204/master/4806.jpg'
    '?width=480&amp;dpr=1&amp;s=none&amp;crop=none"/>'
    "</picture>"
    "<figcaption>"
    "<h2>Kannur, India</h2>"
    "A performer dressed as a Hindu deity jumps through a fire."
    "<small>Photograph: CK Thanseer/Reuters</small>"
    '<div class="share"></div>'
    "</figcaption>"
    "</figure>"
    '<figure class="gallery-image">'
    "<picture>"
    '<source srcSet="https://i.guim.co.uk/img/media/photo2hash/0_0_4698_3132/master/4698.jpg'
    '?width=1020&amp;dpr=2&amp;s=none&amp;crop=none"'
    ' media="(min-width: 980px) and (-webkit-min-device-pixel-ratio: 1.25)"/>'
    '<source srcSet="https://i.guim.co.uk/img/media/photo2hash/0_0_4698_3132/master/4698.jpg'
    '?width=700&amp;dpr=1&amp;s=none&amp;crop=none"'
    ' media="(min-width: 660px)"/>'
    '<img alt="An icon and candles in a church"'
    ' src="https://i.guim.co.uk/img/media/photo2hash/0_0_4698_3132/master/4698.jpg'
    '?width=480&amp;dpr=1&amp;s=none&amp;crop=none"/>'
    "</picture>"
    "<figcaption>"
    "<h2>Seville, Spain</h2>"
    "Penitents stand in front of the statue."
    "<small>Photograph: Ra\u00fal Caro Cadenas/EPA</small>"
    '<div class="share"></div>'
    "</figcaption>"
    "</figure>"
    "</body></html>"
)


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Guardian Photos of the Day",
        data={},
        unique_id=DOMAIN,
    )


@pytest.fixture
def mock_client() -> Generator[AsyncMock, None, None]:
    """Return a mocked Guardian client."""
    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
        autospec=True,
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_validate_connection = AsyncMock(return_value=True)
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)
        yield client


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock, None, None]:
    """Override async_setup_entry for config flow tests."""
    with patch(
        "custom_components.guardian_potd.async_setup_entry",
        return_value=True,
    ) as mock_setup:
        yield mock_setup
