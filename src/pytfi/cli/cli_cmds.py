import os
import sys
from argparse import ArgumentParser, Namespace, _SubParsersAction

# from pprint import pformat
from prettytable import PrettyTable
from typing import Any, Dict, List, Optional, Union, cast, no_type_check

import pytfi
from pytfi import LuasCli, LuasLine, TfiCli, TfiMetaCli
from pytfi import StopInfo

ENV_TFI_GTS_URL = "TFI_GTS_URL"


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

    # def run_command(self, cmd_name: str, args: Namespace) -> None:
    #     self.cmd_list[cmd_name].run(None, args)


class LuasCommand(CliCommand):
    """Base command for all luas sub commands."""
    def __init__(self) -> None:
        super().__init__()
        self._client = LuasCli()

    def _add_stop_parameters(self, cmdlist_parser: _SubParsersAction):
        group = cmdlist_parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--stop", "-s", action='append',
            help="Stop ID e.g. 'bal' for balally. Can be listed with the stops command", default=None)
        group.add_argument("--stop-name", "-n", action='append',
            help="Stop name 'balally'. Can be listed with the stops command", default=None)

    def _get_stop_ids(self, args):
        stops = args.stop or []
        if not stops:
            for name in args.stop_name:
                stops.extend(self._client.get_stop_ids_from_name(name))
        return stops


class TfiCommand(CliCommand):
    """Base command for all luas sub commands."""
    def __init__(self) -> None:
        super().__init__()

    def _add_stop_parameters(self, cmdlist_parser: _SubParsersAction):
        group = cmdlist_parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--stop", "-s", action='append',
            help="Stop ID e.g. '999125' for lansdowne road. Can be listed with the stops command", default=None)
        group.add_argument("--stop-name", "-n", action='append',
            help="Stop name e.g. 'lansdowne road' . Can be listed with the stops command", default=None)

    def _get_stop_ids(self, args):
        stops = args.stop or []
        if not stops:
            for name in args.stop_name:
                stops.extend(self._client.get_stop_ids_from_name(name))
        return stops

    def run(self, args: Namespace) -> None:
        super().run(args)
        self._client = TfiMetaCli(
            args.tfi_gts_url or os.environ.get(ENV_TFI_GTS_URL),
            verify = args.tfi_gts_cert or True,
        )


class MetaCommand(CliCommand):
    """Base command for all transports sub commands."""
    def __init__(self) -> None:
        super().__init__()

    def _add_stop_parameters(self, cmdlist_parser: _SubParsersAction):
        group = cmdlist_parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--stop", "-s", action='append',
            help="Stop ID e.g. '999125' or 'BAL. Can be listed with the stops command", default=None)
        group.add_argument("--stop-name", "-n", action='append',
            help="Stop name e.g. 'lansdowne road' or 'balally' . Can be listed with the stops command", default=None)

    def _get_stop_ids(self, args):
        stops = args.stop or []
        if not stops:
            for name in args.stop_name:
                stops.extend(self._client.get_stop_ids_from_name(name))
        return stops

    def run(self, args: Namespace) -> None:
        super().run(args)
        self._client = TfiMetaCli(
            tfi_url=args.tfi_gts_url or os.environ.get(ENV_TFI_GTS_URL),
            tfi_verify = args.tfi_gts_cert or True,
        )


class VersionCommand(CliCommand):
    """Base command, all command should extend this class."""

    name = "version"
    description = "Display client version"

    def run(self, args: Namespace) -> None:
        print(f"Pytfi version {pytfi.__version__}", file=sys.stderr)


class LuasAllStopsCommand(LuasCommand):
    """Gets the list of LUS stops, optionally filtered by line ."""

    name = "all-stops"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        cmdlist_parser.add_argument("--line", "-l", help="Optional line to filter stops (red or green)", default=None)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        stops = self._client.get_all_stops(line= LuasLine.from_short_name(args.line))
        tab = PrettyTable(['Name', 'Stop ID', 'ParkRide', 'CycleRide', 'Lat,Long'])
        for stop in stops:
            tab.add_row([stop.name, stop.stop_id, stop.has_park, stop.has_cycle, stop.get_coordinates()])
        print(tab)


def print_stop(stop: StopInfo, stop_id: Optional[str] = None):
    if stop:
        tab = PrettyTable(['Name', 'Stop ID', 'Lat,Long', 'Lines', 'ParkRide', 'CycleRide'])
        tab.add_row([stop.name, stop.stop_id, stop.get_coordinates(), stop.lines, stop.has_park, stop.has_cycle])
        print(tab)
        address = stop.get_address()
        print(f"Address: {address['display_name']}")
        print(f"URL: {address['url']}")

        live_data = stop.get_live_data()
        print(f"Live data from {live_data.last_updated}: {live_data.status}")

        lines = {}
        fields = ['Dest', 'Due', 'Delayed']
        hidden_fields = ['DueMin']
        for arrival in live_data.arrivals:
            if arrival.line not in lines:
                lines[arrival.line] = PrettyTable(fields+hidden_fields)
                lines[arrival.line].align["Dest"] = "l"
                lines[arrival.line].align["Due"] = "l"

            due = "DUE" if arrival.due == 0 else f"{arrival.due}min"
            lines[arrival.line].add_row([
                arrival.dest,
                f"{due} ({arrival._expected.isoformat()})",
                f"{arrival.delay}min" if arrival.is_late() else "No",
                arrival.due
            ])

        for line, arrivals_table in lines.items():
            # Only display visible fields, and sort by due time in minutes
            print(f"Arrivals for line {line}:")
            print(arrivals_table.get_string(fields=fields, sortby="DueMin"))
    else:
        print(f"Stop id {stop_id} is not a valid stop")


class LuasStopCommand(LuasCommand):
    """Gets a stop."""

    name = "stop"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        self._add_stop_parameters(cmdlist_parser)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        super().run(args)
        stops = self._client.get_stops(self._get_stop_ids(args))
        for stop_id, stop in stops.items():
            print_stop(stop, stop_id)


class TfiStopCommand(TfiCommand):
    """Gets a stop."""

    name = "stop"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        self._add_stop_parameters(cmdlist_parser)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        super().run(args)
        stops = self._client.get_stops(self._get_stop_ids(args))
        for stop_id, stop in stops.items():
            print_stop(stop, stop_id)


class MetaStopCommand(MetaCommand):
    """Gets a stop."""

    name = "stop"
    description = "Lists the LUAS stops for the selected lines, or all by default."

    def configure_args(self, cmdlist_parser: _SubParsersAction) -> ArgumentParser:
        self._add_stop_parameters(cmdlist_parser)
        return cmdlist_parser

    def run(self, args: Namespace) -> None:
        super().run(args)
        stops = self._client.get_stops(self._get_stop_ids(args))
        for stop_id, stop in stops.items():
            print_stop(stop, stop_id)


COMMAND_LIST: List[CliCommand] = [
    VersionCommand(),
    TransportCommand("luas", [
        LuasAllStopsCommand(),
        LuasStopCommand(),
    ]),
    TransportCommand("tfi", [
        TfiStopCommand(),
    ]),
    TransportCommand("meta", [
        MetaStopCommand(),
    ]),
]
