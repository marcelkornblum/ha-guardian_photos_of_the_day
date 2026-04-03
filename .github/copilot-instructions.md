# Guardian Photos of the Day – Copilot Instructions

## Project overview

This is a Home Assistant custom integration (`guardian_potd`) that fetches the Guardian's "Photos of the Day" gallery via the Guardian Content API and exposes the photos as HA image entities with companion sensors. It targets the Platinum quality scale tier.

## Architecture

- **API client** (`guardian_api/`): Standalone async client using injected `aiohttp.ClientSession`. No HA dependencies.
- **Coordinator** (`coordinator.py`): `DataUpdateCoordinator[Gallery]` polls the API on a configurable interval.
- **Image platform** (`image.py`): `GuardianCurrentPhotoEntity` rotates through photos on a timer; `GuardianPhotoEntity` provides per-photo access (disabled by default).
- **Sensor platform** (`sensor.py`): Companion sensors for the current photo (title/description/credit) and gallery diagnostics.
- **Config flow** (`config_flow.py`): User, reauth, reconfigure, and options flows.
- **Services** (`__init__.py`): refresh, next_photo, previous_photo.

## Coding conventions

- Python 3.12+; use `from __future__ import annotations`.
- Ruff for linting and formatting (line-length 120).
- Strict mypy typing.
- Follow HA integration patterns: `CoordinatorEntity`, `has_entity_name = True`, `translation_key`, device info.
- `PARALLEL_UPDATES = 0` on platform modules.
- Do not add comments to templates (no HTML or Django comments).
- Use `make` targets: `make test`, `make lint`, `make fix`, `make check`, `make test-one t="..."`.

## Testing

- `pytest-homeassistant-custom-component` for HA test harness.
- `aioresponses` for API client tests.
- Fixtures in `tests/conftest.py`.
- Target 95%+ coverage.

## Key domain knowledge

- Guardian API: `content.guardianapis.com/search` with `tag=news/series/ten-best-photographs-of-the-day`, `show-elements=image`, `show-blocks=all`.
- Photos are in `blocks.body[]`; each block has a title (location), bodyTextSummary (caption), and image elements with assets at varying widths.
- WallPanel integration uses `media-entity-image://image.guardian_photos_of_the_day_current_photo`.
