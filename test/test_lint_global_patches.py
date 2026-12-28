"""scripts/lint/check_global_patches.py: test patches that replace a shared
standard-library function are counted, scoped seams are not."""

import importlib.util
import pathlib

SCRIPT_PATH = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "lint" / "check_global_patches.py"


def _lint():
    spec = importlib.util.spec_from_file_location("check_global_patches", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _hits(tmp_path, source, name="test_x.py"):
    test_dir = tmp_path / "test"
    test_dir.mkdir(exist_ok=True)
    (test_dir / name).write_text(source, encoding="utf-8")
    return _lint().find_global_patches(test_dir=test_dir, root=tmp_path).get(f"test/{name}", [])


def test_patches_of_a_shared_stdlib_module_are_found_in_every_form(tmp_path):
    source = (
        "import os\n"  # 1
        "import builtins\n"  # 2
        "from pathlib import Path\n"  # 3
        "from unittest import mock\n"  # 4
        "import ofscraper.x as tool\n"  # 5
        "def test_x(monkeypatch):\n"  # 6
        "    monkeypatch.setattr(tool.time, 'sleep', lambda s: None)\n"  # 7
        "    monkeypatch.setattr(tool.sqlite3, 'connect', None)\n"  # 8
        "    monkeypatch.setattr(os, 'replace', None)\n"  # 9
        "    monkeypatch.setattr(tool.os.path, 'exists', None)\n"  # 10
        "    monkeypatch.setattr(Path, 'home', None)\n"  # 11
        "    monkeypatch.setattr(builtins, 'input', None)\n"  # 12
        "    monkeypatch.setattr('time.sleep', None)\n"  # 13
        "    monkeypatch.delattr(tool.signal, 'SIGUSR1', raising=False)\n"  # 14
        "    with mock.patch('ofscraper.x.subprocess.run'):\n"  # 15
        "        pass\n"  # 16
        "    with mock.patch.object(tool.shutil, 'which'):\n"  # 17
        "        pass\n"  # 18
        "    with monkeypatch.context() as m:\n"  # 19
        "        m.setattr(\n"  # 20
        "            tool.asyncio, 'sleep', None)\n"  # 21
    )
    assert _hits(tmp_path, source) == [7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 20]


def test_seams_owned_by_the_module_and_process_state_are_not_found(tmp_path):
    source = (
        "import sys\n"
        "from unittest import mock\n"
        "import ofscraper.x as tool\n"
        "def test_x(monkeypatch, client):\n"
        "    monkeypatch.setattr(tool, '_sleep', lambda s: None)\n"
        "    monkeypatch.setattr(tool._FileRows, 'lock_timeout', 0.05)\n"
        "    monkeypatch.setattr(sys, 'argv', ['ofscraper'])\n"
        "    monkeypatch.setattr(client.socket, 'send', None)\n"
        "    monkeypatch.setattr('ofscraper.x._connect', None)\n"
        "    monkeypatch.setenv('HOME', '/tmp')\n"
        "    with mock.patch('ofscraper.x.CLOSE_TIMEOUT', 1):\n"
        "        pass\n"
        "    monkeypatch.setattr(tool.time, 'sleep', None)  # allow-global-patch: whole process on purpose\n"
        "    monkeypatch.setattr(\n"
        "        tool.os, 'replace', None,  # allow-global-patch: every caller must fail\n"
        "    )\n"
    )
    assert _hits(tmp_path, source) == []


def test_legacy_tests_are_not_checked(tmp_path):
    (tmp_path / "test" / "legacy").mkdir(parents=True)
    (tmp_path / "test" / "legacy" / "test_old.py").write_text(
        "import os\ndef test_x(monkeypatch):\n    monkeypatch.setattr(os, 'replace', None)\n",
        encoding="utf-8",
    )
    assert _lint().find_global_patches(test_dir=tmp_path / "test", root=tmp_path) == {}


def test_the_baseline_only_goes_down_and_ignores_deleted_files(tmp_path):
    lint = _lint()
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "test_kept.py").write_text("", encoding="utf-8")

    baseline = {"test/test_kept.py": 3, "test/test_deleted.py": 2}
    current = {"test/test_kept.py": 2, "test/test_added.py": 1}
    assert lint.compare(baseline, current, root=tmp_path) == (["test/test_added.py"], ["test/test_kept.py"])


def test_the_repository_is_within_its_baseline():
    assert _lint().main([]) == 0
