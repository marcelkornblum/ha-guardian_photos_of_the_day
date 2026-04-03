"""Shared test fixtures for Guardian Photos of the Day."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.guardian_potd.const import (
    CONF_API_KEY,
    DOMAIN,
)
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


MOCK_API_KEY = "test-api-key-12345"

MOCK_PHOTOS = (
    Photo(
        title="Kannur, India",
        description=(
            "A performer dressed as a Hindu deity jumps through a fire as part of a ritual during Theyyam festival."
        ),
        credit="CK Thanseer/Reuters",
        image_url="https://i.guim.co.uk/img/media/photo1/master/4806.jpg",
        source_width=4806,
        source_height=3204,
    ),
    Photo(
        title="Seville, Spain",
        description="Penitents stand in front of the statue of the Virgin of La Esperanza de Triana.",
        credit="Raúl Caro Cadenas/EPA",
        image_url="https://i.guim.co.uk/img/media/photo2/master/4698.jpg",
        source_width=4698,
        source_height=3132,
    ),
    Photo(
        title="Raipur, India",
        description="People play cricket under a bridge.",
        credit="Shammi Mehra/AFP/Getty Images",
        image_url="https://i.guim.co.uk/img/media/photo3/master/4693.jpg",
        source_width=4693,
        source_height=3128,
    ),
)

MOCK_GALLERY = Gallery(
    gallery_id="news/gallery/2026/apr/03/test-gallery",
    title="Cricket, selfies and Good Friday ceremonies: photos of the day – Friday",
    url="https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery",
    published=datetime(2026, 4, 3, 15, 17, 0, tzinfo=UTC),
    photos=MOCK_PHOTOS,
)


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Guardian Photos of the Day",
        data={CONF_API_KEY: MOCK_API_KEY},
        unique_id=DOMAIN,
    )


@pytest.fixture
def mock_client() -> Generator[AsyncMock, None, None]:
    """Return a mocked Guardian API client."""
    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
        autospec=True,
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_validate_api_key = AsyncMock(return_value=True)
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


def mock_api_response() -> dict[str, Any]:
    """Return a mock Guardian API search response."""
    return {
        "response": {
            "status": "ok",
            "total": 1,
            "results": [
                {
                    "id": "news/gallery/2026/apr/03/test-gallery",
                    "type": "gallery",
                    "webTitle": "Cricket, selfies and Good Friday ceremonies: photos of the day – Friday",
                    "webUrl": "https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery",
                    "webPublicationDate": "2026-04-03T15:17:00Z",
                    "blocks": {
                        "body": [
                            {
                                "title": "Kannur, India",
                                "bodyTextSummary": "A performer dressed as a Hindu deity jumps through a fire.",
                                "elements": [
                                    {
                                        "type": "image",
                                        "imageTypeData": {"credit": "CK Thanseer/Reuters"},
                                        "assets": [
                                            {
                                                "file": "https://i.guim.co.uk/img/media/photo1/500.jpg",
                                                "typeData": {"width": 500, "height": 333},
                                            },
                                            {
                                                "file": "https://i.guim.co.uk/img/media/photo1/master/4806.jpg",
                                                "typeData": {"width": 4806, "height": 3204},
                                            },
                                        ],
                                    }
                                ],
                            },
                            {
                                "title": "Seville, Spain",
                                "bodyTextSummary": "Penitents stand in front of the statue.",
                                "elements": [
                                    {
                                        "type": "image",
                                        "imageTypeData": {"credit": "Raúl Caro Cadenas/EPA"},
                                        "assets": [
                                            {
                                                "file": "https://i.guim.co.uk/img/media/photo2/master/4698.jpg",
                                                "typeData": {"width": 4698, "height": 3132},
                                            }
                                        ],
                                    }
                                ],
                            },
                        ]
                    },
                }
            ],
        }
    }
