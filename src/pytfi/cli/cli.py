import logging
import sys
import traceback
from argparse import ArgumentParser, Namespace
from typing import Dict, List, Optional

from pytfi.cli.cli_cmds import COMMAND_LIST, CliCommand
from pytfi.lib import exceptions

log = logging.getLogger(__name__)


def _setup_logging(level: int = logging.INFO, filename: Optional[str] = None) -> None:
    """Configure standard logging."""
    logging.basicConfig(
        format="%(asctime)s %(filename)s:%(lineno)s %(levelname)s: %(message)s", level=level, filename=filename
    )


def _parse_args(command_list: Dict[str, CliCommand]) -> Namespace:
    parser = ArgumentParser(description="TFI client")
    parser.add_argument("--debug", "-d", default=False, action="store_true", help="Enable debug logging")
    parser.add_argument("--tfi-gts-url", "-u", default=None, 
        help="TFI-GTS url, defautls to http://localhost:7341 if not set through TFI_GTS_URL"
    )
    parser.add_argument("--tfi-gts-cert", "-c", default=None,  help="TFI-GTS certificate, for self signed.")
    client_subparser = parser.add_subparsers(dest="command")
    client_subparser.required = True

    # Add a client
    for cmd in command_list.values():
        cmd_parser = client_subparser.add_parser(cmd.name, help=f"use {cmd.name} client")
        cmd_parser.set_defaults(func=cmd.run)
        cmd.configure_args(cmd_parser)

    args = parser.parse_args()
    args.log_level = logging.DEBUG if args.debug else logging.INFO
    return args


def _build_mapping(cli_list: List[CliCommand]) -> Dict[str, CliCommand]:
    """Build a mapping to get an command from its name."""
    return {cli.name: cli for cli in cli_list}


def main() -> None:
    """Main entry point."""

    cmd_mapping = _build_mapping(COMMAND_LIST)
    args = _parse_args(cmd_mapping)
    _setup_logging(level=args.log_level)

    try:
        args.func(args)
        sys.exit(0)
    # except exceptions.CliArrError as e:
    #     print(f"API error: {e}")
    #     if args.debug:
    #         traceback.print_exc()
    #     sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        if args.debug:
            traceback.print_exc()
        sys.exit(2)
