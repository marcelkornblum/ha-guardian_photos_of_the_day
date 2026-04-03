"""Data models for Guardian Content API responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Photo:
    """A single photo from a Guardian gallery."""

    title: str
    description: str
    credit: str
    image_url: str
    source_width: int
    source_height: int

    def __eq__(self, other: object) -> bool:
        """Compare photos by image URL."""
        if not isinstance(other, Photo):
            return NotImplemented
        return self.image_url == other.image_url

    def __hash__(self) -> int:
        """Hash by image URL."""
        return hash(self.image_url)


@dataclass(frozen=True)
class Gallery:
    """A Guardian Photos of the Day gallery."""

    gallery_id: str
    title: str
    url: str
    published: datetime
    photos: tuple[Photo, ...] = field(default_factory=tuple)

    def __eq__(self, other: object) -> bool:
        """Compare galleries by ID."""
        if not isinstance(other, Gallery):
            return NotImplemented
        return self.gallery_id == other.gallery_id

    def __hash__(self) -> int:
        """Hash by gallery ID."""
        return hash(self.gallery_id)
