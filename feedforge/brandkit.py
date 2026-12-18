"""Brand kit management: fonts, colours, logo and images per brand."""

import json
from dataclasses import dataclass, field, asdict


@dataclass
class BrandKit:
    """A brand's visual identity, stored as JSON and applied at render time."""

    name: str = "Default"
    primary_color: str = "#1A1A2E"
    secondary_color: str = "#16213E"
    accent_color: str = "#E94560"
    background_color: str = "#FFFFFF"
    text_color: str = "#1A1A2E"
    font_name: str = "DejaVuSans"
    logo_path: str | None = None
    fonts: dict = field(default_factory=lambda: {
        "heading": "DejaVuSans-Bold",
        "body": "DejaVuSans",
    })

    def to_dict(self):
        """Return a plain JSON-serialisable dict."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build a BrandKit from a dict, ignoring unknown keys."""
        known = {f.name for f in cls.__dataclass_fields__.values()}
        clean = {k: v for k, v in dict(data or {}).items() if k in known}
        return cls(**clean)

    def save(self, path):
        """Save the brand kit as JSON to ``path``."""
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, ensure_ascii=False)
        return path

    @classmethod
    def load(cls, path):
        """Load a brand kit from a JSON file."""
        with open(path, "r", encoding="utf-8") as handle:
            return cls.from_dict(json.load(handle))


DEFAULT_KIT = BrandKit()
