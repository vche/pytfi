# 
# Client retrieve tfi real time information through [tfi-gtfs rest api](https://github.com/seanblanchfield/tfi-gtfs).
# Requires it to be running
# 
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Type, Tuple, TypeVar, Union

from pytfi.lib.api import BaseCliApi, BaseTransportClient
from pytfi.lib.stop import StopInfo, StopLiveInfo, StopArrival
from pytfi.lib.exceptions import InputException

log = logging.getLogger(__name__)


class TfiArrival(StopArrival):
    
    @classmethod
    def from_dict(cls, next_dict: Dict[str, Any]):                
        expected=next_dict.get('scheduled_arrival')
        scheduled=next_dict.get('real_time_arrival')
        return TfiArrival(
            line=next_dict.get('route'),
            expected=datetime.fromisoformat(expected) if expected else None,
            scheduled=datetime.fromisoformat(scheduled) if scheduled else None,
            dest=next_dict.get('headsign'),
        )


class TfiStopLiveInfo(StopLiveInfo):
    @classmethod
    def from_dict(cls, live_dict: Dict[str, Any]):
        arrivals = [TfiArrival.from_dict(arrival) for arrival in live_dict.get("arrivals", [])]
        return TfiStopLiveInfo(arrivals = arrivals)


class TfiStop(StopInfo):
    @classmethod
    def from_dict(cls, stop_id: str, stop_dict: Dict[str, Any]):
        stop_info = TfiStop(
            stop_id=stop_id,
            name=stop_dict.get("stop_name"),
            lat=float(stop_dict.get("stop_lat", "0.0")),
            long=float(stop_dict.get("stop_lon", "0.0")),
        )
        
        stop_info.set_live_data(TfiStopLiveInfo.from_dict(stop_dict))
        return stop_info

class TfiCli(BaseCliApi, BaseTransportClient):
    """Client for TFI queries. Required https://github.com/seanblanchfield/tfi-gtfs to be running.
    """
    TFI_GTFS_API_BASE_URL="http://localhost:7341"
    TFI_GTFS_API_STOP_PATH="/api/v1/stops"
    TFI_GTFS_API_TIME_PATH="/api/v1/arrivals"

    def __init__(self, host_url = None, verify: Union[bool, str] = True):
        super().__init__(host_url=host_url or self.TFI_GTFS_API_BASE_URL, verify=verify)
        self._stops_cache = {}
        self._stops_names = {}
        log.info(f"TFI-GTS endpoint URL: {self.host_url}")

    def get_stop_info(self, stop_id: str) -> StopInfo:
        """Stop info is the same as stop, as live data are included when getting info."""
        return self.get_stop(stop_id)

    def get_stop_ids_from_name(self, stop_name: str) -> List[str]:
        try:
            stop_numbers = self.request_get(
                path=self.TFI_GTFS_API_STOP_PATH,
                url_params={"name": stop_name}
            )
            numbers = stop_numbers.get(stop_name)
            if not numbers or numbers == "null":
                raise KeyError()
            return numbers
        except KeyError:
            raise InputException(f"Stop name {stop_name} invalid")

    def get_stops(self, stop_ids: List[str]) -> StopInfo:
        """Get full information on a stop, including live timetable."""
        stop_info = self.request_get(
            path=self.TFI_GTFS_API_TIME_PATH,
            url_params={'stop': stop_ids, 'loc': 'true'}
        )
        
        stops = {}
        for stop_id in stop_ids:
            stop = stop_info.get(stop_id)
            if stop:
                stop = TfiStop.from_dict(stop_id, stop)
            stops[stop_id] = stop or None
        # return {stop_id: TfiStop.from_dict(stop_id, stop_info.get(stop_id))  for stop_id in stop_ids}
        return stops
