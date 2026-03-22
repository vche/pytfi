import sys
from argparse import ArgumentParser, Namespace, _SubParsersAction

# from pprint import pformat
from prettytable import PrettyTable
from typing import Any, Dict, List, Optional, Union, cast, no_type_check

import pytfi
from pytfi import LuasCli, LuasLine


class CliCommand:
    """Base command, all command should extend this class."""

    name = ""
    description = ""

    def __init__(self) -> None:
        pass

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        pass


class TransportCommand(CliCommand):
    
    """Base command for commands needing a client, defining subcommands for this client."""
    def __init__(self, name: str, commands: List[CliCommand]) -> None:
        self.name = name
        self.cmd_list = {cmd.name: cmd for cmd in commands}

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        super().configure_args(cmdlist_parser)

        # Add a subparser for each sub command and configure them
        cmd_subparser = cmdlist_parser.add_subparsers(dest=f"{self.name} commands")
        cmd_subparser.required = True
        for cmd in self.cmd_list.values():
            cmd_parser = cmd_subparser.add_parser(cmd.name, help=cmd.description)
            cmd_parser.set_defaults(func=cmd.run)
            cmd.configure_args(cmd_parser)

    def run_command(self, cmd_name: str, args: Namespace) -> None:
        self.cmd_list[cmd_name].run(None, args)


class LuasCommand(CliCommand):
    """Base command for all luas sub commands."""
    def __init__(self) -> None:
        super().__init__()
        self._client = LuasCli()


class VersionCommand(CliCommand):
    """Base command, all command should extend this class."""

    name = "version"
    description = "Display client version"

    def run(self, args: Namespace) -> None:
        print(f"Pytfi version {pytfi.__version__}", file=sys.stderr)


class LuasStopsCommand(LuasCommand):
    """Gets the list of LUS stops, optionally filtered by line ."""

    name = "stops"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        cmdlist_parser.add_argument("--line", "-l", help="Optional line to filter stops (red or green)", default=None)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        stops = self._client.get_stops(line= LuasLine.from_short_name(args.line))
        tab = PrettyTable(['Name', 'Abbrev', 'ParkRide', 'CycleRide', 'Lat,Long'])
        for stop in stops:
            tab.add_row([stop.name, stop.abbrev, stop.has_park, stop.has_cycle, stop.get_coordinates()])
        print(tab)


class LuasStopCommand(LuasCommand):
    """Gets a stop."""

    name = "stop"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        # exclusive, either abbrev or name
        cmdlist_parser.add_argument("--stop", "-s",
            help="Stop abbreviation e.g. 'BAL' for ballaly. Can be listed with the stops command", required=True)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        stop = self._client.get_stop(args.stop)
        print(stop)
        tab = PrettyTable(['Name', 'Abbrev', 'ParkRide', 'CycleRide', 'Lat,Long'])
        tab.add_row([stop.name, stop.abbrev, stop.has_park, stop.has_cycle, stop.get_coordinates()])
        print(tab)
        address = stop.get_address()
        print(f"Address: {address['display_name']}")
        print(f"URL: {address['url']}")

        ttable = stop.get_live_data()
        print(f"Status: {ttable.status}")
        print("Inbound:")
        tab = PrettyTable(['Dest', 'Due'])
        for next in ttable.inbound:
            tab.add_row([next.dest, next.due])
        print(tab)
        print("Outbound:")
        tab = PrettyTable(['Dest', 'Due'])
        for next in ttable.outbound:
            tab.add_row([next.dest, next.due])
        print(tab)


class LuasStopLiveCommand(LuasCommand):
    """Gets a stop timetable."""

    name = "time"
    description = "Get the live status of a LUAS stop."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        # exclusive, either abbrev or name
        cmdlist_parser.add_argument("--stop", "-s",
            help="Stop abbreviation e.g. 'BAL' for ballaly. Can be listed with the stops command", required=True)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        ttable = self._client.get_stop_live(args.stop)
        print(f"Status: {ttable.status}")
        print("Inbound:")
        tab = PrettyTable(['Dest', 'Due'])
        for next in ttable.inbound:
            tab.add_row([next.dest, next.due])
        print(tab)
        print("Outbound:")
        tab = PrettyTable(['Dest', 'Due'])
        for next in ttable.outbound:
            tab.add_row([next.dest, next.due])
        print(tab)


COMMAND_LIST: List[CliCommand] = [
    VersionCommand(),
    TransportCommand("luas", [
        LuasStopsCommand(),
        LuasStopCommand(),
        LuasStopLiveCommand(),
    ]),
]
