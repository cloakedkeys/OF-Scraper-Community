import copy

import cloup as click
from click import UsageError
from cloup.formatting import HelpSection, ensure_is_cloup_formatter

import ofscraper.commands.tools as tools
import ofscraper.utils.args.parse.arguments.utils.retry as retry_helper
from ofscraper.utils.args.parse.group_bundles.advanced_common import main_advanced_args
from ofscraper.utils.args.parse.group_bundles.main import main_program_args

# the options plain --help shows; --help-all shows every option
EVERYDAY_OPTIONS = frozenset(
    {
        "actions",
        "usernames",
        "posts",
        "mediatypes",
        "date",
        "size",
        "site",
        "profile",
        "config",
        "dry_run",
        "daemon",
        "live",
        "live_watch",
        "nfo",
        "block_ads",
        "config_set",
        "log_level",
        "output_level",
        "no_rich",
        "version",
        "help_all",
    }
)
_HELP_ALL = "ofscraper.help_all"

# the commands plain --help lists, with the short forms and presets among
# them; --help-all lists the commands and the offline tools in full
EVERYDAY_COMMANDS = (
    ("download [CREATORS...]", "Download from these creators (--action download -u)"),
    ("live [CREATORS...]", "Record livestreams; --once checks once, --tui opens a dashboard"),
    ("run NAME | --list", "Run a preset from config.json; options typed after it win"),
    ("manual [URLS...]", "Download media from a list of URLs or IDs"),
    ("check AREA", "Open a media table: posts, messages, stories or paid"),
    ("db [TOOL]", "Query the database; 'db --help' lists its tools"),
    ("metadata", "Modify metadata or db files"),
    ("doctor", "Check the setup (config, auth, ffmpeg, keys, folders)"),
    ("health", "Check whether an unattended daemon is healthy"),
)

ALL_EPILOG = (
    tools.help_section()
    + "\n\n\b\nShort forms (creators named without -u):\n"
    "  ofscraper download [CREATORS...] [OPTIONS]   --action download -u CREATORS\n"
    "  ofscraper live [CREATORS...] [--once|--tui]  --live-watch, --live or live_tui\n"
    "  ofscraper manual [URLS...] [OPTIONS]         manual -u URLS"
    + "\n\n\b\nPresets (\"presets\" in config.json):\n"
    "  ofscraper run NAME [OPTIONS]   Run with a preset's options; OPTIONS win\n"
    "  ofscraper run --list           List the presets"
)


def _short_names(option):
    """the option as plain --help shows it: its first short name and its
    first long one, without the older spellings --help-all lists"""
    shorts = [o for o in option.opts if not o.startswith("--")]
    longs = [o for o in option.opts if o.startswith("--")]
    trimmed = copy.copy(option)
    trimmed.opts = [*shorts[:1], *longs[:1]] or option.opts[:1]
    return trimmed


class TieredHelpGroup(click.Group):
    """A group whose --help lists only EVERYDAY_OPTIONS, under their usual
    headings; --help-all lists every option. Parsing is the same either way."""

    def format_params(self, ctx, formatter):
        if ctx.meta.get(_HELP_ALL):
            return super().format_params(ctx, formatter)
        formatter = ensure_is_cloup_formatter(formatter)
        help_option = self.get_help_option(ctx)
        sections = []
        for group in [*self.option_groups, self.get_default_option_group(ctx)]:
            if group.hidden:
                continue
            records = [
                record
                for option in group.options
                if (option.name in EVERYDAY_OPTIONS or option is help_option)
                and (record := _short_names(option).get_help_record(ctx))
            ]
            if records:
                sections.append(HelpSection(heading=group.title, definitions=records))
        formatter.write_many_sections(sections, aligned=self.must_align_option_groups(ctx))

    def format_commands(self, ctx, formatter):
        if ctx.meta.get(_HELP_ALL):
            return super().format_commands(ctx, formatter)
        rows = list(EVERYDAY_COMMANDS)
        with formatter.section("Commands"):
            formatter.write_dl(rows)

    def format_epilog(self, ctx, formatter):
        if ctx.meta.get(_HELP_ALL):
            return super().format_epilog(ctx, formatter)
        formatter.write_paragraph()
        formatter.write_text(
                "Only everyday options and commands are shown, each under one name."
                " Run 'ofscraper --help-all' to see them all."
            )


def _show_all_help(ctx, _param, value):
    if not value or ctx.resilient_parsing:
        return
    ctx.meta[_HELP_ALL] = True
    click.echo(ctx.get_help(), color=ctx.color)
    ctx.exit()


@click.group(
    cls=TieredHelpGroup,
    help="OF-Scraper Options",
    epilog=ALL_EPILOG,
    context_settings=dict(help_option_names=["-h", "--help"]),
    invoke_without_command=True,
    show_constraints=True,
)
@main_program_args
@main_advanced_args
@click.option(
    "--help-all",
    is_flag=True,
    expose_value=False,
    is_eager=True,
    callback=_show_all_help,
    help="Show every option and exit.",
)
@click.pass_context
def program(ctx, *args, **kwargs):
    # a subcommand's own options replace these, so the migration would be
    # dropped without a word
    if ctx.invoked_subcommand and kwargs.get("migrate_sqlite_to_postgres"):
        raise UsageError(
            f"--migrate-sqlite-to-postgres can't be used with '{ctx.invoked_subcommand}'. "
            "Run it on its own: ofscraper --migrate-sqlite-to-postgres PATH"
        )
    ctx = retry_helper.retry_modifiy(ctx)
    from ofscraper.commands.scraper.multi_profile import validate_multi_profile_args

    error = validate_multi_profile_args(ctx.params)
    if error:
        raise UsageError(error, ctx=ctx)
    return ctx.params, ctx.info_name
