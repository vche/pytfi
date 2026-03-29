import json
import logging
import platform
from pathlib import Path
from pprint import pformat
from typing import Any, Dict, List, Optional, Type, TypeVar, Union

import requests  # type: ignore
import xmltodict  # type: ignore

from pytfi.lib.exceptions import ClientException, DecodingException, ServerException, RedirectionException
from pytfi.lib.stop import StopInfo, StopLiveInfo, StopArrival

log = logging.getLogger(__name__)
json_dict = Dict[str, Any]
json_list = List[json_dict]
json_data = Union[json_dict, json_list]


class BaseCliApi:
    """Low level base API client class.

    Provides basic requests access (put/get/post/delete) to an API, handling api key and basic authentication
    """

    def __init__(
        self, host_url: str, 
        api_key: Optional[str] = None, username: Optional[str] = None, password: Optional[str] = None,
        verify: Union[bool, str] = True
    ) -> None:
        """HTTP API client from host url and optional authentication.

        Args:
            host_url (str): Host url to sonarr. e.g http://192.168.0.5 or http://www.example.com
            api_key (str):  API key for the service. If specified, it will be sent as an X-Api-Key header
            username (str): Username to use for basic authentication. Both username and password are needed to use auth.
            password (str): Password to use for basic authentication. Both username and password are needed to use auth.
        """
        self._host_url = host_url
        self._api_key = api_key
        self._session = self._build_session(username, password)
        self._invalid_path_chars = '<>:"/\\|?*' if platform.system() == "Windows" else "/"
        self._verify = verify

    def __enter__(self):
        # The session is created in the constructor, nothing to do here
        if not self._session:
            raise ClientException("The object cannot be reused in context manager, it must be recreated.")

    def __exit__(self, exc_type, exc_value, exc_tb):
        self.close()

    @property
    def host_url(self) -> str:
        return self._host_url

    @property
    def api_key(self) -> str:
        return self._api_key

    def _build_session(self, username: Optional[str], password: Optional[str]) -> requests.Session:
        session = requests.Session()
        session.auth = requests.auth.HTTPBasicAuth(username, password) if username and password else None
        session.headers = self._set_default_header()  # type: ignore
        return session

    def _set_default_header(self) -> Dict[str, str]:
        """Build a default header containing the api key."""
        headers =  {"Accept": "*/*"}
        if self.api_key:
            headers["X-Api-Key"] = self.api_key
        return headers

    def set_verification(self, verify: Union[bool, str] = True):
        self._verify = verify

    def request(
        self,
        method: str,
        path: str,
        url_params: Optional[Dict[str, Any]] = None,
        json_data: Optional[json_data] = None,
    ) -> json_data:
        """Send a request to the host API

        Args:
            method:
            path (str): host endpoint path. Must start with a '/'. e.g. /api/queue
            url_params (Optional[Dict[str, Any]]): Optional list of query parameters. e.g. {'term': 'some keyword'}
            json_data (Optional[json_data]): Optional JSON data to send
        Returns:
            requests.models.Response: Response object form requests.
        Raises:
            ClientException for failures to send the request
            ServerException with error code and message for 4xx server errors
            RedirectionException with error code and message for 3xx server errors
        """
        request_url = f"{self.host_url}{path}"
        log.debug("Request sent: %s %s params: %s data: %s", method, request_url, url_params, json_data)
        try:
            res = self._session.request(method, request_url, params=url_params, json=json_data,verify=self._verify)
            log.debug("Result %s, Body %s", res.status_code, res.content)
        except Exception as e:
            raise ClientException(f"Error sending request {request_url}: {e}")
        if res.status_code >= 400:
            raise ServerException(
                f"Error from {request_url}, status: {res.status_code}, msg: {pformat(res.content.decode())}",
                status_code=res.status_code,
                response=res.content.decode(),
            )
        elif res.status_code >= 300:
            raise RedirectionException(
                f"Redirection from {request_url}, status: {res.status_code}, msg: {pformat(res.content.decode())}",
                status_code=res.status_code,
                response=res.content.decode(),
            )
        try:
            content = res.headers.get('Content-Type')
            if "application/json" in content:
                return res.json()
            elif "xml" in content or "html" in content:
                return xmltodict.parse(res.text)
            elif "text" in content:
                return res.text
            else:
                return res.content
        except Exception as e:
            raise DecodingException(f"Error parsing response {res.content} from {request_url} type {content}: {e}")

    def request_get(self, path: str, url_params: Optional[Dict[str, Any]] = None) -> json_data:
        """Shortcut for request withe method=get."""
        return self.request("GET", path, url_params=url_params)

    def request_post(self, path: str, json_data: Optional[json_data] = None) -> json_data:
        """Shortcut for request withe method=post."""
        return self.request("POST", path, json_data=json_data)

    def request_put(
        self,
        path: str,
        json_data: Optional[json_data] = None,
        url_params: Optional[Dict[str, Any]] = None,
    ) -> json_data:
        """Shortcut for request withe method=put."""
        return self.request("PUT", path, json_data=json_data, url_params=url_params)

    def request_delete(self, path: str, url_params: Optional[Dict[str, Any]] = None) -> json_data:
        """Shortcut for request withe method=delete."""
        return self.request("DELETE", path, url_params=url_params)

    def close(self) -> None:
        """Close session with the endpoint."""
        if self._session:
            self._session.close()
            self._session = None

    def to_path(self, basename: str) -> Path:
        """Remove invalid chars from a file/directory name depending on the platform."""
        for c in self._invalid_path_chars:
            basename = basename.replace(c, "")
        return Path(basename)


class BaseTransportClient:
    """Client for transport system queries.

    Defines the required interfaces/
    """

    def get_stop_ids_from_name(self, stop_name: str) -> List[str]:
        raise  NotImplementedError

    def get_stops(self, stop_ids: List[str]) -> StopInfo:
        raise  NotImplementedError
