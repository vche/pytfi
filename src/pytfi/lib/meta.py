# 
# Meta client, offering a generic transport client interface and calling the service specific service
# e.g call it giving luas and bus stops  for instance
# 

import logging

from pytfi.lib.api import BaseCliApi, BaseTransportClient
from pytfi.lib.luas import LuasCli
from pytfi.lib.tfi import TfiCli
from pytfi.lib.stop import StopInfo, StopLiveInfo, StopArrival
from pytfi.lib.exceptions import (
    ClientException, DecodingException, ServerException, RedirectionException, InputException, InternalException
)
from typing import List, Union

log = logging.getLogger(__name__)


class TfiMetaCli(BaseTransportClient):
    """Client for all TFI queries."""

    def __init__(self, tfi_url = None, tfi_verify: Union[bool, str] = True):
        self._transports = [
            LuasCli(),
            TfiCli(tfi_url, verify=tfi_verify),
        ]

    def get_stop_ids_from_name(self, stop_name: str) -> List[str]:
        """Get the stop id related to this name, or raise an InputException.
        """
        for transport in self._transports:
            try:
                return transport.get_stop_ids_from_name(stop_name)
            except InputException:
                # Try the next client
                pass
        raise InputException(f"Unkown stop {stop_name}")

    def get_stops(self, stop_ids: List[str]) -> StopInfo:
        """Get the info on all stops, querying all clients"""
        stops = {}
        missing_stops = stop_ids
        for transport in self._transports:
            if missing_stops:
                stops.update(transport.get_stops(missing_stops))
                missing_stops = [stop_id for stop_id, stop_info in stops.items() if not stop_info]

        return stops
