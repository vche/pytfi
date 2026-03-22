from enum import Enum
import json
import logging
import platform
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Tuple, TypeVar, Union
import requests  # type: ignore
import xmltodict  # type: ignore

from pytfi.lib.api import BaseCliApi
from pytfi.lib.exceptions import (
    ClientException, DecodingException, ServerException, RedirectionException, InputException, InternalException
)

log = logging.getLogger(__name__)
json_dict = Dict[str, Any]
json_list = List[json_dict]
json_data = Union[json_dict, json_list]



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


class LuasDueNext:
    def __init__(self, due: str, dest: str):
        self._due = due
        self._dest = dest
    
    @classmethod
    def from_dict(cls, next_dict: Dict[str, Any]):
        return LuasDueNext(
            due=next_dict.get('@dueMins'),
            dest=next_dict.get('@destination'),
        )

    @property
    def due(self) -> str:
        return self._due

    @property
    def dest(self) -> str:
        return self._dest


class LuasStopLiveInfo:
    EXPECTED="due"

    def __init__(self, 
        last_updated: datetime = datetime.now(),
        status: str = "",
        inbound: List[LuasDueNext] = [], outbound: List[LuasDueNext] = []
    ):
        self._last_updated = last_updated
        self._status = status
        self._inbound = inbound
        self._outbound= outbound

    # def __repr__(self):        
    #     return f"{self.name}({self.abbrev})"

    @property
    def status(self):
        return self._status

    @property
    def last_updated(self):
        return self._last_updated

    @property
    def inbound(self):
        return self._inbound

    @property
    def outbound(self):
        return self._outbound

    @classmethod
    def from_dict(cls, live_dict: Dict[str, Any]):
        def parse_direction(stops):
            if isinstance(stops, dict):
                dues = [LuasDueNext.from_dict(stops)]
            elif isinstance(stops, list):
                dues = [LuasDueNext.from_dict(stop) for stop in stops]
                dues.sort(key=lambda x: x.due if x.due.lower() != LuasStopLiveInfo.EXPECTED else "0")
            return dues

        stop_info = live_dict.get('stopInfo', {})
        inbound = []
        outbound = []
        for direction in stop_info.get('direction', {}):
            (direction)
            if direction.get("@name") == "Inbound":
                inbound = parse_direction(direction.get('tram'))
            elif direction.get("@name") == "Outbound":
                outbound = parse_direction(direction.get('tram'))
        return LuasStopLiveInfo(
            last_updated=datetime.fromisoformat(stop_info.get('@created')),
            status=stop_info.get('message'),
            inbound = inbound, outbound=outbound,
        )


class LuasStop:
    def __init__(self, line: LuasLine, abbrev: str, name: str, park: bool, cycle: bool, lat: float, long: float):
        self._line = line
        self._name = name
        self._abbrev = abbrev
        self._has_park = park
        self._has_cycle = cycle
        self._lat = lat
        self._long = long
        self._liva_data = None

    def __repr__(self):
        return f"{self.name}({self.abbrev})"

    @classmethod
    def from_dict(cls, line: LuasLine, stop_dict: Dict[str, Any]):
        return LuasStop(
            line=line,
            abbrev=stop_dict.get("@abrev"),
            name=stop_dict.get("#text"),
            park=bool(int(stop_dict.get("@isParkRide", '0'))),
            cycle=bool(int(stop_dict.get("@isCycleRide", '0'))),
            lat=float(stop_dict.get("@lat", "0.0")),
            long=float(stop_dict.get("@long", "0.0")),
        )

    @property
    def line(self) -> LuasLine:
        return self._line

    @property
    def name(self) -> str:
        return self._name

    @property
    def abbrev(self) -> str:
        return self._abbrev

    @property
    def has_park(self) -> bool:
        return self._has_park

    @property
    def has_cycle(self) -> bool:
        return self._has_cycle

    @property
    def host_url(self) -> str:
        return self._host_url
    
    def set_live_data(self, timetable: LuasStopLiveInfo):
        self._liva_data = timetable
    
    def get_live_data(self):
        return self._liva_data
    
    def get_coordinates(self) -> Tuple[float, float]:
        return self._lat, self._long

    def get_address(self) -> Dict[str, Any]:
        resp = requests.get("https://nominatim.openstreetmap.org/reverse",          
            headers={'User-Agent': 'curl/8.7.1'},
            params={'format': 'json', 'lat': str(self._lat), 'lon': str(self._long), 
                    'zoom':'18', 'addressdetails': '1'
            },
        )

        try:
            address_dict = resp.json()
            response_dict = {
                'osm_id': address_dict['osm_id'],
                'name': address_dict['name'],
                'display_name': address_dict['display_name'],
                'address': address_dict['address'],
                'url': f"https://www.openstreetmap.org/node/{address_dict['osm_id']}",
                # 'url': f"https://nominatim.openstreetmap.org/ui/details.html?place_id={address_dict['place_id']}",
            }
            return response_dict
        except Exception as e:
            raise InternalException("Location not found for lat={self._lat}, long={self._long}")


class LuasCli(BaseCliApi):
    """Low level base API client class.

    Provides basic requests access (put/get/post/delete) to an API, handling api key and basic authentication
    """
    LUAS_API_BASE_URL="https://luasforecasts.rpa.ie/"
    LUAS_API_BASE_PATH="xml/get.ashx"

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
                self._stops_cache[luas_stop.abbrev.lower()] = luas_stop
                self._stops_names[luas_stop.name] = luas_stop.abbrev

    def get_stops(self, line: Optional[LuasLine] = None) -> List[LuasStop]:
        if not self._stops_cache:
            stops_xml = self.request_get(path=self.LUAS_API_BASE_PATH, url_params=self._default_url_params("stops"))
            lines_dict = xmltodict.parse(stops_xml).get("stops", {}).get('line')
            self._cache_stops(lines_dict)

        # line
        if line:
            return list(filter(lambda stop: stop.line == line, self._stops_cache.values()))
        else:
            return self._stops_cache.values()

    def get_stop_info(self, stop_abbrev: str) -> LuasStop:
        self.get_stops()
        try:
            return self._stops_cache[stop_abbrev.lower()]
        except KeyError:
            raise InputException(f"Stop abbreviation {stop_abbrev} invalid. Must be one of {self._stops_cache.keys()}")

    def get_stop_info_from_name(self, stop_name: str) -> LuasStop:
        self.get_stops()
        try:
            return self.get_stop_info(self._stops_names[stop_name])
        except KeyError:
            names = [stop.name for stop in self._stops_cache.values()]
            raise InputException(f"Stop name {stop_name} invalid. Must be one of {names}")

    def get_stop_live(self, stop_abbrev: str) -> LuasStopLiveInfo:
        try:
            timetable_xml = self.request_get(
                path=self.LUAS_API_BASE_PATH,
                url_params=self._default_url_params("forecast", {"stop": stop_abbrev})
            )
            table_dict = xmltodict.parse(timetable_xml)
            timetable = LuasStopLiveInfo.from_dict(table_dict)
            return timetable
        except RedirectionException as e:
            raise Exception("Request error, maybe wrong stop abbreviation ?") from e

    def get_stop(self, stop_abbrev: str) -> LuasStop:
        """Get full information on a stop, including live timetable."""
        stop = self.get_stop_info(stop_abbrev)
        timetable = self.get_stop_live(stop_abbrev)
        stop.set_live_data(timetable)
        return stop

