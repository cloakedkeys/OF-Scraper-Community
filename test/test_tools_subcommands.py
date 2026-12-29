"""Tests for running offline tools as ``ofscraper <tool>``."""

import os
import pathlib
import subprocess
import sys

import pytest

import ofscraper.__main__ as entrypoint
import ofscraper.commands.tools as tools
import ofscraper.utils.args.parse.commands.main as main_cmd

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("tool_name", sorted(tools.TOOLS))
def test_every_tool_in_table_imports(tool_name):
    loader, summary = tools.TOOLS[tool_name]
    assert summary
    fn = loader()
    assert callable(fn)


@pytest.mark.parametrize("tool_name", sorted(tools.TOOLS))
def test_tool_name_routes_to_module_main_with_remaining_args(monkeypatch, tool_name):
    received = {}
    load_called = False

    def fake_main(argv=None):
        received["argv"] = argv
        received["prog"] = sys.argv[0]
        return 7

    def fake_load():
        nonlocal load_called
        load_called = True

    monkeypatch.setitem(tools.TOOLS, tool_name, (lambda: fake_main, "summary"))
    monkeypatch.setattr(entrypoint.load, "main", fake_load)

    saved_argv = list(sys.argv)
    code = entrypoint.main([tool_name, "--flag", "value"])
    assert code == 7
    assert received == {"argv": ["--flag", "value"], "prog": f"ofscraper {tool_name}"}
    assert not load_called
    assert sys.argv == saved_argv


def _record_tool(monkeypatch, tool_name, received):
    def fake_main(argv=None):
        received.append({"tool": tool_name, "argv": argv, "prog": sys.argv[0]})
        return 7

    monkeypatch.setitem(tools.TOOLS, tool_name, (lambda: fake_main, "summary"))


@pytest.mark.parametrize("short_name", sorted(tools.DB_TOOLS))
def test_db_tool_runs_the_same_tool_as_its_old_name(monkeypatch, short_name):
    received = []
    load_called = []
    for name in tools.TOOLS:
        _record_tool(monkeypatch, name, received)
    monkeypatch.setattr(entrypoint.load, "main", lambda: load_called.append(True))

    saved_argv = list(sys.argv)
    old_name = tools.DB_TOOLS[short_name]
    assert entrypoint.main(["db", short_name, "--flag", "value"]) == 7
    assert entrypoint.main([old_name, "--flag", "value"]) == 7

    new, old = received
    assert new == {"tool": old_name, "argv": ["--flag", "value"], "prog": f"ofscraper db {short_name}"}
    assert old == {"tool": old_name, "argv": ["--flag", "value"], "prog": f"ofscraper {old_name}"}
    assert load_called == []
    assert sys.argv == saved_argv


@pytest.mark.parametrize(
    "argv, usage",
    [
        (["db", "verify"], "ofscraper db verify"),
        (["verify"], "ofscraper verify"),
        (["db", "rename"], "ofscraper db rename"),
        (["rename_to_format"], "ofscraper rename_to_format"),
    ],
)
def test_usage_line_names_the_command_as_typed(monkeypatch, capsys, argv, usage):
    monkeypatch.setattr(entrypoint.load, "main", lambda: pytest.fail("normal startup ran"))
    with pytest.raises(SystemExit) as exc:
        entrypoint.main([*argv, "--help"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.startswith(f"usage: {usage} ")


@pytest.mark.parametrize(
    "module, usage",
    [("verify", "ofscraper verify"), ("rename_to_format", "ofscraper rename_to_format")],
)
def test_usage_line_run_as_a_module_keeps_the_old_name(monkeypatch, capsys, module, usage):
    main = tools.TOOLS[module][0]()
    monkeypatch.setattr(sys, "argv", [f"{module}.py"])
    with pytest.raises(SystemExit):
        main(["--help"])
    assert capsys.readouterr().out.startswith(f"usage: {usage} ")


def test_db_tools_cover_every_offline_tool_but_the_setup_checks():
    assert set(tools.DB_TOOLS.values()) == set(tools.TOOLS) - {"doctor", "health"}


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["--help"],
        ["db"],
        ["db", "--help"],
        # an option value that happens to be a tool name is still the db query
        ["db", "-u", "verify"],
        ["db", "--username", "move", "--export", "verify"],
        ["--profile", "x", "stash_sync"],
        ["--profile", "x", "db", "verify"],
        # only the short names live under db
        ["db", "move_creator_files"],
        ["db", "doctor"],
    ],
)
def test_non_tool_first_arg_reaches_load_main(monkeypatch, argv):
    called = []
    received = []
    for name in tools.TOOLS:
        _record_tool(monkeypatch, name, received)
    monkeypatch.setattr(entrypoint.load, "main", lambda: called.append(True))
    result = entrypoint.main(argv)
    assert result is None
    assert called == [True]
    assert received == []


@pytest.mark.slow
@pytest.mark.parametrize("tool_name", sorted(tools.TOOLS) + [f"db {name}" for name in sorted(tools.DB_TOOLS)])
def test_tool_help_in_empty_home_creates_nothing(tmp_path, tool_name):
    empty_home = tmp_path / "home"
    empty_home.mkdir()
    env = {
        **os.environ,
        "HOME": str(empty_home),
        "USERPROFILE": str(empty_home),
        "PYTHONPATH": str(ROOT),
        # unreachable PostgreSQL URL: normal startup would try to connect and fail
        "OFSC_DATABASE_URL": "postgresql://user:pass@127.0.0.1:1/nonexistent",
    }
    proc = subprocess.run(
        [sys.executable, "-m", "ofscraper", *tool_name.split(), "--help"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert f"usage: ofscraper {tool_name}" in proc.stdout
    assert list(empty_home.iterdir()) == []


def test_main_help_lists_offline_tools():
    assert main_cmd.program.epilog is not None
    assert "ofscraper db <tool>" in main_cmd.program.epilog
    for name in [*tools.DB_TOOLS, "doctor", "health"]:
        assert name in main_cmd.program.epilog
