import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Type, Tuple, TypeVar, Union
import requests  # type: ignore

from pytfi.lib.exceptions import InternalException

log = logging.getLogger(__name__)

class TransportType(Enum):
    BUS = "BUS",
    DART = "DART",
    LUAS = "LUAS",
    OTHER = "OTHER",


class StopArrival:
    def __init__(self, line: str, dest: str, scheduled: Optional[datetime] = None, expected: Optional[datetime] = None):
        self._line = line
        self._expected = expected or scheduled
        self._scheduled = scheduled or expected
        self._dest = dest
    
    @property
    def due(self) -> int:
        return int((self._expected - datetime.now().replace(second=0, microsecond=0)).total_seconds() / 60)

    @property
    def dest(self) -> str:
        return self._dest

    @property
    def scheduled(self) -> datetime:
        return self._scheduled

    @property
    def expected(self) -> datetime:
        return self._expected

    @property
    def line(self) -> str:
        return self._line

    def delay(self) -> int:
        return int((self._expected - self._scheduled).total_seconds() / 60)
    
    def is_late(self) -> bool:
        return (self.delay() > 0)
    
    def transport_type(self) -> TransportType:
        if self.line.lower.contains("dart"):
            return TransportType.DART
        elif self.line.lower.contains("luas"):
            return TransportType.LUAS
        else:
            return TransportType.BUS


class StopLiveInfo:

    def __init__(self, 
        last_updated: datetime = None,
        status: str = "",
        arrivals: List[StopArrival] = []
    ):
        self._last_updated = last_updated or datetime.now().replace(second=0, microsecond=0)
        self._status = status
        self._arrivals = arrivals

    def __repr__(self):        
        return f"StopLiveInfo({self.last_updated})"

    @property
    def status(self):
        return self._status

    @property
    def last_updated(self):
        return self._last_updated

    @property
    def arrivals(self):
        return self._arrivals

    @classmethod
    def from_dict(cls, live_dict: Dict[str, Any]):
        raise NotImplementedError


class StopInfo:
    def __init__(
            self, stop_id: str, name: str, lines: List[str] = [], lat: float = 0.0, long: float = 0.0,
            park: bool = False, cycle: bool = False
        ):
        self._lines = lines
        self._name = name
        self._stop_id = stop_id
        self._has_park = park
        self._has_cycle = cycle
        self._lat = lat
        self._long = long
        self._live_data = None
        self._address_dict = None

    def __repr__(self):
        return f"{self.name}({self.stop_id})"

    @property
    def lines(self) -> List[str]:
        return self._lines

    @property
    def name(self) -> str:
        return self._name

    @property
    def stop_id(self) -> str:
        return self._stop_id

    @property
    def has_park(self) -> bool:
        return self._has_park

    @property
    def has_cycle(self) -> bool:
        return self._has_cycle

    @property
    def host_url(self) -> str:
        return self._host_url
    
    def set_live_data(self, timetable: StopLiveInfo):
        self._live_data = timetable
    
    def get_live_data(self) -> StopLiveInfo:
        return self._live_data
    
    def get_coordinates(self) -> Tuple[float, float]:
        return self._lat, self._long

    def get_address(self) -> Dict[str, Any]:
        """Get the detailed address and map link from lat/long coordinates."""
        if not self._address_dict:
            resp = requests.get("https://nominatim.openstreetmap.org/reverse",  
                #  nominatim requires a proper user agent being set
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
                }
                # Cache results
                self._address_dict = response_dict
            except Exception as e:
                raise InternalException("Location not found for lat={self._lat}, long={self._long}")

        return self._address_dict
