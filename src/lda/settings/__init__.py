"""Settings: what they are, where they come from and which source wins.

    from lda.settings import load_settings

    loaded = load_settings()
    loaded.settings.logging.level

Files in this package:
    model.py    every setting, its default and its rules
    sources.py  reads the settings file, .env, the environment and --set
    loader.py   combines the sources, checks everything and explains mistakes
    secrets.py  API keys and the local API token
    manager.py  the settings in use now, and changes while the app is running
    writer.py   saves a change to config.toml
"""

from lda.settings.loader import LoadedSettings, SettingsError, load_settings
from lda.settings.model import Settings
from lda.settings.secrets import MissingKeyError, Secrets

__all__ = [
    "LoadedSettings",
    "MissingKeyError",
    "Secrets",
    "Settings",
    "SettingsError",
    "load_settings",
]
