"""Profile menu choices must survive a restart."""

from ofscraper.managers.profile import ProfileManager
from ofscraper.utils import settings
from ofscraper.utils.args import globals as args_globals
from ofscraper.utils.config import config, file
from ofscraper.utils.paths.common import get_config_home


def test_promote_active_profile_to_default(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(config, "config", None)
    monkeypatch.setattr(settings, "settings", {})
    args = settings.get_args(copy=True)
    args.profile = args.config = None
    monkeypatch.setattr(args_globals, "args", args)
    file.make_config()
    (get_config_home() / "alternate_profile").mkdir(exist_ok=True)
    profiles = ProfileManager()
    profiles.switch_profile("alternate_profile")
    assert file.open_config()["main_profile"] == "main_profile"
    profiles.switch_profile("alternate_profile", permanent=True)
    assert file.open_config()["main_profile"] == "alternate_profile"
    assert settings.get_args().profile is None
