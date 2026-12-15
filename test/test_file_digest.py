import subprocess
import sys

import xxhash

from ofscraper.utils.digest import file_digest


def test_digest_matches_xxh128_for_any_block_size(tmp_path):
    path = tmp_path / "media.bin"
    data = bytes(range(256)) * 9000
    path.write_bytes(data)
    expected = xxhash.xxh128(data).hexdigest()
    assert file_digest(path) == expected
    assert file_digest(path, 7) == expected
    assert file_digest(str(path), 1 << 20) == expected


def test_empty_file(tmp_path):
    path = tmp_path / "empty"
    path.write_bytes(b"")
    assert file_digest(path) == xxhash.xxh128(b"").hexdigest()


def test_scraper_verify_and_collision_checks_agree(tmp_path, monkeypatch):
    import ofscraper.commands.scraper.actions.utils.paths as paths
    import ofscraper.commands.verify as verify
    import ofscraper.utils.hash as hash_

    monkeypatch.setattr(hash_.of_env, "getattr", lambda key: 3)
    path = tmp_path / "clip.mp4"
    path.write_bytes(b"same bytes everywhere")
    monkeypatch.setattr(hash_, "fileHashes", {})
    expected = file_digest(path)
    assert hash_._calc_hash(path) == expected
    assert verify.file_hash(path) == expected
    assert paths._file_hash(path) == expected


def test_digest_module_imports_without_settings():
    code = (
        "import sys, ofscraper.utils.digest;"
        "sys.exit('ofscraper.utils.settings' in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-2000:]
