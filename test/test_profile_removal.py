from ofscraper.managers import profile


def test_preserve_saved_default_while_another_profile_is_active(tmp_path, monkeypatch):
    monkeypatch.setattr(profile.common_paths, "get_config_home", lambda: tmp_path)
    monkeypatch.setattr(profile.profile_data, "get_active_profile", lambda: "temp_profile")
    monkeypatch.setattr(profile.profile_data, "get_current_config_profile", lambda: "main_profile")
    saved = tmp_path / "main_profile"
    other = tmp_path / "old_profile"
    saved.mkdir()
    other.mkdir()
    manager = profile.ProfileManager()
    manager.delete_profile(saved.name)
    assert saved.is_dir()
    manager.delete_profile(other.name)
    assert not other.exists()
