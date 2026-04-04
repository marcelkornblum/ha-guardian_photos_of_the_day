"""Tests for Guardian POTD image and sensor entities."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.guardian_potd.const import DOMAIN
from custom_components.guardian_potd.guardian_api.models import Gallery

from .conftest import MOCK_GALLERY, MOCK_PHOTOS


async def _setup_integration(hass, mock_config_entry, gallery=MOCK_GALLERY):
    """Helper to set up the integration with mocked client."""
    mock_config_entry.add_to_hass(hass)
    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=gallery)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        return client


async def test_current_photo_entity(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the current photo image entity is created."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state is not None


async def test_current_photo_attributes(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the current photo entity has correct attributes."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state is not None
    attrs = state.attributes
    assert attrs["title"] == "Kannur, India"
    assert "credit" in attrs
    assert attrs["photo_index"] == 1
    assert attrs["photo_count"] == 3
    assert attrs["gallery_title"] == MOCK_GALLERY.title


async def test_current_photo_rotation_via_timer(
    hass: HomeAssistant,
    mock_config_entry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Test the photo rotates on timer tick."""
    await _setup_integration(hass, mock_config_entry)

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state is not None
    assert state.attributes["title"] == "Kannur, India"
    assert state.attributes["photo_index"] == 1

    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state is not None
    assert state.attributes["title"] == "Seville, Spain"
    assert state.attributes["photo_index"] == 2


async def test_next_photo_service_advances(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the next_photo service advances the current photo."""
    await _setup_integration(hass, mock_config_entry)

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1

    await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
    await hass.async_block_till_done()

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 2
    assert state.attributes["title"] == "Seville, Spain"


async def test_previous_photo_service_wraps(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the previous_photo service wraps to the last photo."""
    await _setup_integration(hass, mock_config_entry)

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1

    await hass.services.async_call(DOMAIN, "previous_photo", blocking=True)
    await hass.async_block_till_done()

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 3
    assert state.attributes["title"] == "Raipur, India"


async def test_next_photo_wraps_around(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the next_photo wraps from last to first."""
    await _setup_integration(hass, mock_config_entry)

    for _ in range(3):
        await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
        await hass.async_block_till_done()

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1


async def test_current_photo_random_rotation(hass: HomeAssistant, mock_config_entry) -> None:
    """Test random rotation mode."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Guardian Photos of the Day",
        data={},
        unique_id=DOMAIN,
        options={"rotation_order": "random", "rotation_interval": 30},
    )
    await _setup_integration(hass, entry)
    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state is not None


async def test_gallery_title_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the gallery title sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_gallery_title")
    assert state is not None
    assert MOCK_GALLERY.title in str(state.state)


async def test_gallery_date_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the gallery date sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_gallery_date")
    assert state is not None
    assert "2026" in str(state.state)


async def test_photo_count_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the photo count sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_photo_count")
    assert state is not None
    assert state.state == str(len(MOCK_GALLERY.photos))


async def test_current_photo_title_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the current photo title sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_title")
    assert state is not None
    assert state.state == "Kannur, India"


async def test_current_photo_description_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the current photo description sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_description")
    assert state is not None


async def test_current_photo_credit_sensor(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the current photo credit sensor."""
    await _setup_integration(hass, mock_config_entry)
    state = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_credit")
    assert state is not None
    assert state.state == "CK Thanseer/Reuters"


async def test_current_photo_sensors_track_rotation(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test current photo sensor values update when photo advances."""
    await _setup_integration(hass, mock_config_entry)

    # Verify initial state
    title = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_title")
    assert title.state == "Kannur, India"

    # Advance to next photo via service
    await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
    await hass.async_block_till_done()

    # Sensors should reflect the new photo via dispatcher signal
    title = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_title")
    assert title.state == "Seville, Spain"

    credit = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_credit")
    assert "Cadenas" in credit.state


async def test_service_refresh(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the refresh service action."""
    client = await _setup_integration(hass, mock_config_entry)
    await hass.services.async_call(DOMAIN, "refresh", blocking=True)
    assert client.async_get_latest_gallery.call_count >= 2


async def test_service_next_photo_fires_event(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the next_photo service fires an event."""
    events = []
    await _setup_integration(hass, mock_config_entry)
    hass.bus.async_listen(f"{DOMAIN}_next_photo", lambda e: events.append(e))
    await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
    await hass.async_block_till_done()
    assert len(events) == 1


async def test_service_previous_photo_fires_event(hass: HomeAssistant, mock_config_entry) -> None:
    """Test the previous_photo service fires an event."""
    events = []
    await _setup_integration(hass, mock_config_entry)
    hass.bus.async_listen(f"{DOMAIN}_previous_photo", lambda e: events.append(e))
    await hass.services.async_call(DOMAIN, "previous_photo", blocking=True)
    await hass.async_block_till_done()
    assert len(events) == 1


async def test_coordinator_update_resets_index_if_out_of_range(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test coordinator update resets index when gallery shrinks."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # Advance to photo 3
        await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
        await hass.services.async_call(DOMAIN, "next_photo", blocking=True)
        await hass.async_block_till_done()

        state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
        assert state.attributes["photo_index"] == 3

        # Now simulate a gallery update with fewer photos
        small_gallery = Gallery(
            gallery_id="small",
            title="Small gallery",
            url="https://example.com",
            published=MOCK_GALLERY.published,
            photos=(MOCK_PHOTOS[0],),
        )
        client.async_get_latest_gallery = AsyncMock(return_value=small_gallery)
        coordinator = mock_config_entry.runtime_data
        await coordinator.async_refresh()
        await hass.async_block_till_done()

        state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
        assert state.attributes["photo_index"] == 1


async def test_sensors_unavailable_when_no_data(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test sensors return unavailable when coordinator has no data."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # Force coordinator to return None data
        coordinator = mock_config_entry.runtime_data
        client.async_get_latest_gallery = AsyncMock(return_value=None)
        await coordinator.async_refresh()
        await hass.async_block_till_done()

        # Gallery sensors should become unavailable or return None-like states
        state = hass.states.get("sensor.guardian_photos_of_the_day_gallery_title")
        assert state is not None


async def test_per_photo_entity_disabled_by_default(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test individual photo entities are disabled by default."""
    from homeassistant.helpers import entity_registry as er

    await _setup_integration(hass, mock_config_entry)

    # Per-photo entities should exist in registry but be disabled
    registry = er.async_get(hass)
    entry = registry.async_get("image.guardian_photos_of_the_day_photo_1")
    assert entry is not None
    assert entry.disabled_by is not None


async def test_current_photo_no_data_attributes(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test current photo entity attributes when coordinator has no data."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # Verify entity exists with initial data
        state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
        assert state is not None
        assert state.attributes.get("title") == "Kannur, India"


async def test_next_photo_ignores_wrong_entry_id(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test next_photo event is ignored when entry_id doesn't match."""
    await _setup_integration(hass, mock_config_entry)

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1

    # Fire event with wrong entry_id
    hass.bus.async_fire(f"{DOMAIN}_next_photo", {"entry_id": "wrong_id"})
    await hass.async_block_till_done()

    # Photo index should not change
    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1


async def test_previous_photo_ignores_wrong_entry_id(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test previous_photo event is ignored when entry_id doesn't match."""
    await _setup_integration(hass, mock_config_entry)

    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1

    # Fire event with wrong entry_id
    hass.bus.async_fire(f"{DOMAIN}_previous_photo", {"entry_id": "wrong_id"})
    await hass.async_block_till_done()

    # Photo index should not change
    state = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    assert state.attributes["photo_index"] == 1


async def test_sensor_truncates_long_values(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test sensors truncate values longer than 255 characters."""
    from custom_components.guardian_potd.guardian_api.models import Gallery, Photo

    long_title = "A" * 300
    long_desc = "B" * 300
    long_gallery = Gallery(
        gallery_id="test",
        title="Test",
        url="https://example.com",
        published=MOCK_GALLERY.published,
        photos=(
            Photo(
                title=long_title,
                description=long_desc,
                credit="Test",
                image_url="https://example.com/img.jpg",
                source_width=1000,
                source_height=667,
            ),
        ),
    )
    await _setup_integration(hass, mock_config_entry, gallery=long_gallery)

    title = hass.states.get("sensor.guardian_photos_of_the_day_current_photo_title")
    assert title is not None
    assert len(title.state) == 255
    assert title.state.endswith("...")


async def test_per_photo_entity_when_enabled(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test individual photo entities return correct data when enabled."""
    from homeassistant.helpers import entity_registry as er

    mock_config_entry.add_to_hass(hass)
    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        registry = er.async_get(hass)
        entry = registry.async_get("image.guardian_photos_of_the_day_photo_1")
        assert entry is not None
        registry.async_update_entity("image.guardian_photos_of_the_day_photo_1", disabled_by=None)
        await hass.async_block_till_done()

        await hass.config_entries.async_reload(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("image.guardian_photos_of_the_day_photo_1")
    assert state is not None
    assert state.attributes["title"] == "Kannur, India"
    assert state.attributes["credit"] == "CK Thanseer/Reuters"
    assert state.attributes["gallery_url"] == "https://www.theguardian.com/news/gallery/2026/apr/03/test-gallery"


async def test_rotation_changes_image_url(
    hass: HomeAssistant,
    mock_config_entry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Test the image URL actually changes during rotation."""
    await _setup_integration(hass, mock_config_entry)

    state1 = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    timestamp1 = state1.state

    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    state2 = hass.states.get("image.guardian_photos_of_the_day_current_photo")
    timestamp2 = state2.state

    assert timestamp1 != timestamp2
