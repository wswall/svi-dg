from __future__ import annotations

import os
from requests import Session, Response
from requests.adapters import HTTPAdapter, Retry
import json
from collections.abc import Mapping
from typing import Any


ComponentList = list[dict[str, str | float | list[str]]]
PanoMetadata = dict[str, str | int | float | ComponentList]


def _init_session(max_retries, backoff_factor, status_forcelist):
    session = Session()
    retry = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    return session


class StreetViewClient:

    MAX_RETRIES = 5
    BACKOFF_FACTOR = 1
    STATUS_FORCELIST = [502, 503, 504]
    ENDPOINTS = {
        "image": "https://maps.googleapis.com/maps/api/streetview?",
        "session": "https://tile.googleapis.com/v1/createSession?",
        "metadata": "https://tile.googleapis.com/v1/streetview/metadata?",
        "search": "https://tile.googleapis.com/v1/streetview/panoIds?",
    }

    def __init__(
        self,
        session: Session | None = None,
        language: str = "en-US",
        region: str = "DE",
    ):
        if session is not None:
            self.session = session
        else:
            self.session = _init_session(
                self.MAX_RETRIES, self.BACKOFF_FACTOR, self.STATUS_FORCELIST
            )

        response = self._post(
            self.ENDPOINTS["session"],
            {"mapType": "streetview", "language": language, "region": region},
            {"key": os.environ["GSV_KEY"]},
        )
        self.token = response.json()["session"]

    def _get(self, endpoint: str, params: dict[str, Any]) -> Response:
        # Session GET request with API key added on the fly
        if not "key" in params:
            params.update({"key": os.environ["GSV_KEY"]})
        return self.session.get(endpoint, params=params)

    def _post(
        self, endpoint: str, data: Mapping[str, Any], params: dict[str, Any]
    ) -> Response:
        # Session POST request with API key added on the fly
        if not "key" in params:
            params.update({"key": os.environ["GSV_KEY"]})
        return self.session.post(
            endpoint,
            params=params,
            data=json.dumps(data),
            headers={"Content-type": "application/json"},
        )

    def get_pano_ids(
        self, locations: list[dict[str, Any]], radius: int = 10
    ) -> dict[str, list[str]]:
        data = {"locations": locations, "radius": radius}
        params = {"session": self.token}
        return self._post(self.ENDPOINTS["search"], data, params).json()

    def get_metadata(self, pano_id: str) -> PanoMetadata:
        params = {"session": self.token, "panoId": pano_id}
        return self._get(self.ENDPOINTS["metadata"], params).json()

    def get_image(
        self,
        pano_id: str | None = None,
        location: str | None = None,
        size: str = "640x640",
        **kwargs,
    ) -> bytes:
        if not pano_id or location:
            raise ValueError("Either 'pano_id' or 'location' must be provided.")
        for kw in kwargs:
            if kw not in ["heading", "fov", "pitch"]:
                raise ValueError(f"Invalid parameter: {kw}")
        if pano_id:
            params = {"pano": pano_id, "size": size, **kwargs}
        else:
            params = {"location": location, "size": size, **kwargs}
        return self._get(self.ENDPOINTS["image"], params).content
