"""Domain invariants without network, browser or live database."""

from copy import deepcopy
from pathlib import Path
import sys
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
import hotel
from seed import records


@pytest.fixture
def state():
    data = dict(rows=deepcopy(records), revision=1, off=["reception2"])
    hotel.enrich(data)
    return data


def test_idempotent_fixture_adoption(state):
    state["rows"]["room101"]["details"]["name"] = "Preserve me"
    saved = deepcopy(state)
    hotel.enrich(state)
    assert state == saved


def test_occupancy_and_ownership(state):
    row = state["rows"]["booking101"]
    hotel.change_status(state, row, "arrived")
    assert state["rows"]["room101"]["status"] == "occupied"
    assert state["rows"]["stay101"]["owner"] == "guest"
    with pytest.raises(HTTPException):
        hotel.change_status(state, state["rows"]["room101"], "available")
    hotel.change_status(state, row, "departed")
    assert state["rows"]["room101"]["status"] == "available"
    assert state["rows"]["stay101"]["status"] == "departed"


def test_wrong_assignee_rejected(state):
    edit = hotel.Edit(
        details=dict(
            kind="cleaning", roomId="101", description="Laundry", employee="maintenance"
        )
    )
    with pytest.raises(HTTPException) as exc:
        hotel.store(state, "cleaning", "new", edit)
    assert exc.value.status_code == 422


@pytest.mark.parametrize(
    "bad",
    [
        dict(kind="profile", name="Test", email="not-an-email"),
        dict(kind="room", name="Test", capacity=0),
        dict(kind="invoice", bookingId="101", cents=-1),
        dict(kind="room", name="Test", capacity=2, owner="guest"),
    ],
)
def test_bad_input(bad):
    with pytest.raises(ValidationError):
        hotel.Edit(details=bad)
