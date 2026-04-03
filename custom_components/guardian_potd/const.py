"""Constants for the Guardian Photos of the Day integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "guardian_potd"

CONF_API_KEY: Final = "api_key"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_MAX_PHOTOS: Final = "max_photos"
CONF_ROTATION_INTERVAL: Final = "rotation_interval"
CONF_ROTATION_ORDER: Final = "rotation_order"

DEFAULT_SCAN_INTERVAL: Final = timedelta(hours=4)
DEFAULT_MAX_PHOTOS: Final = 20
DEFAULT_ROTATION_INTERVAL: Final = 30
DEFAULT_ROTATION_ORDER: Final = "sequential"

ROTATION_ORDER_SEQUENTIAL: Final = "sequential"
ROTATION_ORDER_RANDOM: Final = "random"

ATTR_TITLE: Final = "title"
ATTR_DESCRIPTION: Final = "description"
ATTR_CREDIT: Final = "credit"
ATTR_GALLERY_TITLE: Final = "gallery_title"
ATTR_GALLERY_URL: Final = "gallery_url"
ATTR_SOURCE_WIDTH: Final = "source_width"
ATTR_SOURCE_HEIGHT: Final = "source_height"
ATTR_PHOTO_INDEX: Final = "photo_index"
ATTR_PHOTO_COUNT: Final = "photo_count"

PLATFORMS: Final = ["image", "sensor"]

CURRENT_PHOTO_INDEX: Final = "current_photo_index"
SIGNAL_PHOTO_INDEX_CHANGED: Final = f"{DOMAIN}_photo_index_changed"
