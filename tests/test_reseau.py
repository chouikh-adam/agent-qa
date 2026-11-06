"""Tests reseau optionnels des cibles externes."""
from __future__ import annotations

import urllib.request

import pytest

pytestmark = pytest.mark.reseau


@pytest.mark.parametrize(
    "url",
    [
        "https://www.saucedemo.com/",
        "https://the-internet.herokuapp.com/",
    ],
)
def test_cible_externe_repond(url: str) -> None:
    with urllib.request.urlopen(url, timeout=20) as reponse:
        assert reponse.status == 200
