# 
# Client to retrieve real time luas information from LUAS official forecasting 
# [api](https://data.gov.ie/dataset/luas-forecasting-api/resource/078346e0-fe7f-4e71-9c51-21c78520dc3d)
# 

from enum import Enum
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Tuple, TypeVar, Union

from pytfi.lib.api import BaseCliApi, BaseTransportClient
from pytfi.lib.stop import StopInfo, StopLiveInfo, StopArrival
from pytfi.lib.exceptions import RedirectionException, InputException

log = logging.getLogger(__name__)


class LuasLine(Enum):
    RED_LINE = "Luas Red Line"
    GREEN_LINE = "Luas Green Line"

    @classmethod
    def from_short_name(cls, short_name: str) -> LuasLine:
        if not short_name:
            return None
        for e in cls:
            if short_name in e.value.lower():
                return e
        raise Exception(f"Invalid short name {short_name} for line, should be `red` or `green`")


class LuasArrival(StopArrival):
    
    @classmethod
    def from_dict(cls, line:str, last_updated: datetime, next_dict: Dict[str, Any]):
        due = next_dict.get('@dueMins').lower()
        due = int(due) if due != "due" else 0        
        return LuasArrival(
            line=line,
            expected=last_updated + timedelta(minutes=due),
            dest=next_dict.get('@destination'),
        )


class LuasStopLiveInfo(StopLiveInfo):
    @classmethod
    def from_dict(cls, line: str, live_dict: Dict[str, Any]):
        arrivals = []
        stop_info = live_dict.get('stopInfo', {})
        last_updated=datetime.fromisoformat(stop_info.get('@created')).replace(second=0, microsecond=0)

        for direction in stop_info.get('direction', {}):
            stops = direction.get('tram')
            full_line = f"{line} ({direction.get('@name')})"
            if isinstance(stops, dict):
                arrivals.append([LuasArrival.from_dict(full_line, last_updated, stops)])
            elif isinstance(stops, list):
                arrivals.extend([LuasArrival.from_dict(full_line, last_updated, stop) for stop in stops])

        return LuasStopLiveInfo(
            last_updated=datetime.fromisoformat(stop_info.get('@created')),
            status=stop_info.get('message'),
            arrivals = arrivals,
        )


class LuasStop(StopInfo):
    @classmethod
    def from_dict(cls, line: LuasLine, stop_dict: Dict[str, Any]):
        return LuasStop(
            stop_id=stop_dict.get("@abrev"),
            name=stop_dict.get("#text"),
            lines=[line.value],
            park=bool(int(stop_dict.get("@isParkRide", '0'))),
            cycle=bool(int(stop_dict.get("@isCycleRide", '0'))),
            lat=float(stop_dict.get("@lat", "0.0")),
            long=float(stop_dict.get("@long", "0.0")),
        )


class LuasCli(BaseCliApi, BaseTransportClient):
    """Client for LUAS queries.
    """
    LUAS_API_BASE_URL="https://luasforecasts.rpa.ie"
    LUAS_API_BASE_PATH="/xml/get.ashx"

    def __init__(self):
        super().__init__(host_url=self.LUAS_API_BASE_URL)
        self._stops_cache = {}
        self._stops_names = {}
    

    def _default_url_params(self, action: str, aux: Dict[str, Any] = {}) -> Dict[str, Any]:
        params = {'action': action, 'encrypt': 'false'}
        params.update(aux)
        return params

    def _cache_stops(self, lines_dict: Dict[str, Any]):
        for line_dict in lines_dict:
            line = LuasLine(line_dict.get('@name'))                
            for stop in line_dict.get("stop", []):
                luas_stop = LuasStop.from_dict(line, stop)
                self._stops_cache[luas_stop.stop_id.lower()] = luas_stop
                self._stops_names[luas_stop.name.lower()] = luas_stop.stop_id

    def _get_stop_info(self, stop_id: str) -> StopInfo:
        self.get_all_stops()
        try:
            return self._stops_cache[stop_id.lower()]
        except KeyError:
            raise InputException(f"Stop id {stop_id} invalid. Must be one of {self._stops_cache.keys()}")

    def _get_stop_live(self, stop_id: str, line: str) -> StopLiveInfo:
        try:
            table_dict = self.request_get(
                path=self.LUAS_API_BASE_PATH,
                url_params=self._default_url_params("forecast", {"stop": stop_id})
            )
            timetable = LuasStopLiveInfo.from_dict(line, table_dict)
            return timetable
        except RedirectionException as e:
            raise Exception("Request error, maybe wrong stop abbreviation ?") from e

    def _get_stop(self, stop_id: str) -> StopInfo:
        """Get full information on a stop, including live timetable."""
        stop = self._get_stop_info(stop_id)
        timetable = self._get_stop_live(stop_id, stop.lines[0])
        stop.set_live_data(timetable)
        return stop

    def get_all_stops(self, line: Optional[LuasLine] = None) -> List[StopInfo]:
        if not self._stops_cache:
            stops_xml = self.request_get(path=self.LUAS_API_BASE_PATH, url_params=self._default_url_params("stops"))
            lines_dict = stops_xml.get("stops", {}).get('line')
            self._cache_stops(lines_dict)

        # line
        if line:
            return list(filter(lambda stop: line.value in stop.lines, self._stops_cache.values()))
        else:
            return self._stops_cache.values()

    def get_stop_ids_from_name(self, stop_name: str) -> List[str]:
        self.get_all_stops()
        try:
            return [self._stops_names[stop_name.lower()]]
        except KeyError:
            raise InputException(f"Stop name {stop_name} invalid. Must be one of {self._stops_names.keys()}")

    def get_stops(self, stop_ids: List[str]) -> List[StopInfo]:
        """Get full information on a list of stops, including live timetable."""
        stops = {}
        for stop_id in stop_ids:
            try:
                stops[stop_id] = self._get_stop(stop_id)
            except Exception as e:
                stops[stop_id] = None
        # return {stop_id: self._get_stop(stop_id) for stop_id in stop_ids if stop_id}
        return stops

