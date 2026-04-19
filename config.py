"""
Configuration manager for Chiming Clock.
Loads and saves user settings to a JSON file.
"""

import json
import os

# Settings file lives next to the script
_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
_CONFIG_PATH = os.path.join(_CONFIG_DIR, "settings.json")

_DEFAULTS = {
    "start_hour": 7,
    "end_hour": 22,
    "muted": False,
    "chime_at_00": True,
    "chime_at_15": True,
    "chime_at_30": True,
    "chime_at_45": True,
}


def load() -> dict:
    """Load settings from disk, falling back to defaults."""
    if os.path.exists(_CONFIG_PATH):
        try:
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Merge with defaults so new keys are always present
            merged = {**_DEFAULTS, **data}
            return merged
        except (json.JSONDecodeError, OSError):
            pass
    return dict(_DEFAULTS)


def save(settings: dict) -> None:
    """Persist settings to disk."""
    with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def defaults() -> dict:
    """Return a copy of the default settings."""
    return dict(_DEFAULTS)
