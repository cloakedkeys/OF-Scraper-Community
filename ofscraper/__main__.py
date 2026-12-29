import sys

import ofscraper.commands.tools as tools
import ofscraper.main.open.load as load


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if args and args[0] in tools.TOOLS:
        return tools.run(args[0], args[1:])
    # ofscraper db <tool>: the db command itself takes no positional
    # arguments, so a tool name right after it can't be one of its values
    if len(args) > 1 and args[0] == "db" and args[1] in tools.DB_TOOLS:
        return tools.run(tools.DB_TOOLS[args[1]], args[2:], prog=f"ofscraper db {args[1]}")
    load.main()


if __name__ == "__main__":
    sys.exit(main())
