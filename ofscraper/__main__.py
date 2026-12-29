import sys

import ofscraper.commands.tools as tools
import ofscraper.main.open.load as load


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if args and args[0] in tools.TOOLS:
        return tools.run(args[0], args[1:])
    if args and args[0] == "run":
        import ofscraper.commands.run as run_preset

        return run_preset.main(args[1:], start=load.main)
    load.main()


if __name__ == "__main__":
    sys.exit(main())
