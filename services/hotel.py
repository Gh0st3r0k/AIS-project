"""Hotel document invariants. The caller authorizes every command before applying it."""

from datetime import date, timedelta
from typing import Annotated, Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

Key = Annotated[str, Field(pattern=r"^[1-9][0-9]{2,5}$")]
Label = Annotated[str, Field(min_length=2, max_length=80)]
staff = [
    "reception",
    "reception2",
    "housekeeping",
    "housekeeping2",
    "finance",
    "maintenance",
]


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Profile(Fields):
    kind: Literal["profile"]
    name: Label
    email: str = Field(pattern=r"^[^@\s]+@example\.org$", max_length=100)


class Room(Fields):
    kind: Literal["room"]
    name: Label
    capacity: int = Field(ge=1, le=8)


class Booking(Fields):
    kind: Literal["booking"]
    profileId: Key
    roomId: Key
    arrival: date
    departure: date


class Task(Fields):
    kind: Literal["cleaning", "incident"]
    roomId: Key
    description: Label
    employee: Literal["housekeeping", "housekeeping2", "maintenance"]


class Invoice(Fields):
    kind: Literal["invoice"]
    bookingId: Key
    cents: int = Field(gt=0, le=100000000)


Details = Annotated[
    Profile | Room | Booking | Task | Invoice, Field(discriminator="kind")
]


class Edit(Fields):
    details: Details
    revision: int = Field(default=0, ge=0)


class Record(Fields):
    resource: str
    id: Key
    owner: str
    status: str
    revision: int
    details: Details | None = None


def ensure(ok, code=409):
    if not ok:
        raise HTTPException(code, "conflict" if code == 409 else "invalid")


def enrich(state):
    rows = state["rows"]
    for index, name in enumerate(["Alex River", "Mira Lake"]):
        k = str(101 + index)
        start = date.today() + timedelta(days=index)
        rows.setdefault(
            "profile" + k,
            dict(
                resource="profile",
                id=k,
                revision=1,
                owner=rows["booking" + k]["owner"],
                status="active",
            ),
        )
        for module, values in {
            "profile": dict(name=name, email=name.split()[0].lower() + "@example.org"),
            "room": dict(name="Studio " + k, capacity=index + 1),
            "booking": dict(
                profileId=k,
                roomId=k,
                arrival=start.isoformat(),
                departure=(start + timedelta(days=2)).isoformat(),
            ),
            "invoice": dict(bookingId=k, cents=14500 + index * 6000),
            "cleaning": dict(
                roomId=k,
                description=["Linen", "Towels"][index],
                employee=rows["cleaning" + k]["owner"],
            ),
            "incident": dict(
                roomId=k,
                description=["Heating", "Window"][index],
                employee="maintenance",
            ),
        }.items():
            rows[module + k].setdefault("details", dict(kind=module, **values))
        rows["stay" + k].setdefault("details", rows["booking" + k]["details"])
    for i, employee in enumerate(staff):
        k = str(101 + i)
        rows.setdefault(
            "roster" + k,
            dict(
                id=k,
                resource="roster",
                owner=employee,
                status="off" if employee in state["off"] else "shift",
                revision=1,
            ),
        )


def sync_booking(rows, row):
    rows["stay" + row["id"]] = dict(row, resource="stay")


def store(state, module, key, edit):
    rows = state["rows"]
    details = edit.details
    ensure(module == details.kind, 422)
    creating = key == "new"
    if creating:
        ids = [int(r["id"]) for r in rows.values() if r["resource"] == module]
        ensure(max(ids) < 999999 and edit.revision == 0)
        key = str(max(ids) + 1)
        initial = dict(
            booking="reserved",
            room="available",
            profile="active",
            invoice="unpaid",
            cleaning="open",
            incident="open",
        )
        rows[module + key] = dict(
            id=key, resource=module, owner="", revision=0, status=initial[module]
        )
    row = rows[module + key]
    ensure(row["revision"] == edit.revision)
    ensure(
        row["status"]
        not in ["paid", "done", "arrived", "departed", "cancelled", "archived"]
    )
    others = [r for r in rows.values() if r["resource"] == module and r["id"] != key]
    if isinstance(details, Booking):
        profile = rows.get("profile" + details.profileId)
        ensure(
            profile
            and profile["status"] == "active"
            and "room" + details.roomId in rows
        )
        ensure(details.arrival < details.departure, 422)
        for other in others:
            d = other["details"]
            if (
                other["status"] in ["reserved", "arrived"]
                and d["roomId"] == details.roomId
            ):
                ensure(
                    details.departure.isoformat() <= d["arrival"]
                    or details.arrival.isoformat() >= d["departure"]
                )
        row["owner"] = profile["owner"]
    elif isinstance(details, Task):
        ensure("room" + details.roomId in rows)
        ensure((module == "incident") == (details.employee == "maintenance"), 422)
        row["owner"] = details.employee
    elif isinstance(details, Invoice):
        ensure("booking" + details.bookingId in rows)
    else:
        field = "email" if module == "profile" else "name"
        ensure(
            all(
                r["details"][field].casefold() != getattr(details, field).casefold()
                for r in others
            )
        )
    row.update(details=details.model_dump(mode="json"), revision=row["revision"] + 1)
    if module == "booking":
        sync_booking(rows, row)
    state["revision"] += 1
    return row


def change_status(state, row, status):
    rows = state["rows"]
    module = row["resource"]
    if module == "booking":
        transitions = {
            "reserved": ["arrived", "cancelled"],
            "arrived": ["departed", "reserved"],
            "departed": [],
            "cancelled": [],
        }
        ensure(status in transitions[row["status"]])
        room = rows["room" + row["details"]["roomId"]]
        if status == "arrived":
            ensure(room["status"] == "available")
        if status != "cancelled":
            room.update(
                status="occupied" if status == "arrived" else "available",
                revision=room["revision"] + 1,
            )
    if module == "room":
        ensure(
            not any(
                r["resource"] == "booking"
                and r["status"] == "arrived"
                and r["details"]["roomId"] == row["id"]
                for r in rows.values()
            )
        )
    if module == "profile" and status == "archived":
        ensure(
            not any(
                r["resource"] == "booking"
                and r["status"] in ["arrived", "reserved"]
                and r["details"]["profileId"] == row["id"]
                for r in rows.values()
            )
        )
    if module == "roster":
        set_shift(state, row["owner"], status == "shift")
        return
    row.update(status=status, revision=row["revision"] + 1)
    if module == "booking":
        sync_booking(rows, row)
    state["revision"] += 1


def set_shift(state, user, active):
    off = set(state["off"])
    if active:
        off.discard(user)
    else:
        off.add(user)
    state["off"] = sorted(off)
    item = next(
        r
        for r in state["rows"].values()
        if r["resource"] == "roster" and r["owner"] == user
    )
    item.update(status="shift" if active else "off", revision=item["revision"] + 1)
    state["revision"] += 1
