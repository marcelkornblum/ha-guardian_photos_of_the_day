# Guardian Photos of the Day for Home Assistant

[![HACS][hacs-badge]][hacs-url]
[![CI][ci-badge]][ci-url]
[![GitHub Release][release-badge]][release-url]

A custom [Home Assistant](https://www.home-assistant.io/) integration that brings [The Guardian's Photos of the Day](https://www.theguardian.com/news/series/ten-best-photographs-of-the-day) gallery into your smart home.

Designed for use with [WallPanel](https://github.com/j-a-n/lovelace-wallpanel) as a screensaver but is completely flexible.

## Features

- **Rotating current photo** — an image entity that cycles through the latest gallery, perfect for WallPanel screensavers
- **Companion sensors** — title, description, and credit sensors that stay in sync with the current photo for info overlays
- **Individual photo entities** — one image entity per photo (disabled by default) for direct access
- **Gallery diagnostics** — gallery title, date, and photo count sensors
- **Service actions** — refresh data, advance to next/previous photo
- **Configurable** — polling interval, photo count, rotation speed, sequential or random order

## Installation

### HACS (recommended)

1. Open HACS → **Integrations** → three-dot menu → **Custom repositories**
2. Add `https://github.com/marcelkornblum/ha-gpotd` as an **Integration**
3. Search for "Guardian Photos of the Day" and install
4. Restart Home Assistant

### Manual

Copy `custom_components/guardian_potd/` into your `config/custom_components/` directory and restart Home Assistant.

## Setup

1. Get a free API key from the [Guardian Open Platform](https://open-platform.theguardian.com/access/)
2. Go to **Settings → Devices & Services → Add Integration**
3. Search for **Guardian Photos of the Day**
4. Enter your API key

### Options

After setup, configure via the integration's options:

| Option            | Default    | Range               | Description                                              |
| ----------------- | ---------- | ------------------- | -------------------------------------------------------- |
| Polling interval  | 240 min    | 30 – 1440           | How often to check for a new gallery                     |
| Max photos        | 20         | 1 – 30              | Number of individual photo entities to create            |
| Rotation interval | 30 sec     | 5 – 3600            | How long each photo is shown on the current photo entity |
| Rotation order    | Sequential | Sequential / Random | Order of photo rotation                                  |

## Entities

### Image

| Entity                                           | Default  | Description                                       |
| ------------------------------------------------ | -------- | ------------------------------------------------- |
| `image.guardian_photos_of_the_day_current_photo` | Enabled  | Rotating photo — the main entity for screensavers |
| `image.guardian_photos_of_the_day_photo_N`       | Disabled | Individual photo N from the gallery               |

The current photo entity has these state attributes:

- `title` — location heading (e.g. "Seville, Spain")
- `description` — full caption
- `credit` — photographer / agency
- `photo_index` — current position (1-based)
- `photo_count` — total photos in gallery
- `gallery_title`, `gallery_url` — gallery metadata
- `source_width`, `source_height` — original image dimensions

### Sensor

| Entity                               | Category   | Description                              |
| ------------------------------------ | ---------- | ---------------------------------------- |
| `sensor.…_current_photo_title`       | —          | Title of the currently displayed photo   |
| `sensor.…_current_photo_description` | —          | Caption of the currently displayed photo |
| `sensor.…_current_photo_credit`      | —          | Credit of the currently displayed photo  |
| `sensor.…_gallery_title`             | Diagnostic | Full gallery headline                    |
| `sensor.…_gallery_date`              | Diagnostic | Gallery publication timestamp            |
| `sensor.…_photo_count`               | Diagnostic | Number of photos in the gallery          |

### Service Actions

| Service                        | Description                                      |
| ------------------------------ | ------------------------------------------------ |
| `guardian_potd.refresh`        | Force re-fetch the gallery from the Guardian API |
| `guardian_potd.next_photo`     | Advance to the next photo                        |
| `guardian_potd.previous_photo` | Go back to the previous photo                    |

## WallPanel Integration

This integration is designed to work with [WallPanel](https://github.com/j-a-n/lovelace-wallpanel) for a beautiful photo screensaver with captions.

### Screensaver image source

In your WallPanel configuration, use the current photo entity as the image source:

```yaml
wallpanel:
  enabled: true
  idle_time: 60
  image_url: media-entity-image://image.guardian_photos_of_the_day_current_photo
  image_fit: cover
```

### Info overlay with captions

To show photo captions on the screensaver, add entity cards to WallPanel's info box:

```yaml
wallpanel:
  info_animation_duration_x: 0
  cards:
    - type: markdown
      content: >
        ## {{ states('sensor.guardian_photos_of_the_day_current_photo_title') }}

        {{ states('sensor.guardian_photos_of_the_day_current_photo_description') }}

        *{{ states('sensor.guardian_photos_of_the_day_current_photo_credit') }}*
```

### Full example

```yaml
wallpanel:
  enabled: true
  idle_time: 120
  image_url: media-entity-image://image.guardian_photos_of_the_day_current_photo
  image_fit: cover
  cards:
    - type: markdown
      content: >
        ## {{ states('sensor.guardian_photos_of_the_day_current_photo_title') }}

        {{ states('sensor.guardian_photos_of_the_day_current_photo_description') }}

        *{{ states('sensor.guardian_photos_of_the_day_current_photo_credit') }}*
  badges: []
  style:
    wallpanel-screensaver-info-box:
      "--wp-card-width": 450px
      background: "linear-gradient(transparent, rgba(0,0,0,0.7))"
      bottom: 0
      left: 0
      right: 0
      padding: 16px
```

## Development

```bash
# Install test dependencies
pip install -r requirements_test.txt

# Run all checks
make check

# Lint only
make lint

# Auto-fix lint issues
make fix

# Run tests
make test

# Run a specific test
make test-one t="test_user_flow"
```

## License

[MIT](LICENSE)

---

[hacs-badge]: https://img.shields.io/badge/HACS-Custom-41BDF5.svg
[hacs-url]: https://github.com/hacs/integration
[ci-badge]: https://github.com/marcelkornblum/ha-gpotd/actions/workflows/ci.yml/badge.svg
[ci-url]: https://github.com/marcelkornblum/ha-gpotd/actions/workflows/ci.yml
[release-badge]: https://img.shields.io/github/v/release/marcelkornblum/ha-gpotd
[release-url]: https://github.com/marcelkornblum/ha-gpotd/releases
