"""Contextual evidence and governance actions. No authority to edit IAM or active policies."""

from typing import Literal
from uuid import UUID, uuid4
import time
from pydantic import BaseModel, ConfigDict, Field
from directory import Person
from seed import modules, extensions


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Scope(Input):
    subject: str = Field(min_length=1, max_length=64)
    resource: str = Field(min_length=1, max_length=32)


class Resolution(Input):
    outcome: Literal["keep", "change", "revoke"]
    justification: str = Field(min_length=4, max_length=400)
    grant: int | None = Field(default=None, ge=1)


class Finding(Input):
    decision: UUID
    finding: str = Field(min_length=4, max_length=400)
    recommendation: str = Field(min_length=4, max_length=400)
    refer: Literal["policies", "reviews"]


class Report(Finding):
    actor: str
    at: float
    evidence: dict


class Assignment(BaseModel):
    ids: list[str]
    shift: bool | None
    revision: int


class Operations(BaseModel):
    services: dict[str, bool]
    catalog: dict[str, list[str]]


class Review(BaseModel):
    assignment: Assignment | None = None
    id: UUID
    at: float
    openedBy: str
    subject: Person
    resource: str
    version: int
    rules: list[dict]
    grants: list[dict]
    resolution: Resolution | None = None
    resolvedBy: str | None = None
    resolvedAt: float | None = None
    referral: str | None = None


class Overview(BaseModel):
    users: list[Person]
    catalog: dict[str, list[str]]
    services: dict[str, bool]
    reviews: list[Review]
    reports: list[Report]
    version: int


def catalog():
    return {
        m: (
            ["read"]
            if m == "stay"
            else ["read", "update"]
            if m == "roster"
            else ["read", "update", "create", "edit"]
        )
        for m in modules
    }


def create(state, person, resource, actor, assignment):
    active = state["active"]
    rules = state["versions"][active - 1]["rules"] + extensions
    grants = [
        dict(g, number=i)
        for i, g in enumerate(state["grants"], 1)
        if g["user"] == person.username and g["resource"] == resource
    ]
    review = Review(
        id=uuid4(),
        at=time.time(),
        openedBy=actor,
        assignment=assignment,
        subject=person,
        resource=resource,
        version=active,
        rules=[
            r for r in rules if r["role"] in person.roles and r["resource"] == resource
        ],
        grants=grants,
    )
    state.setdefault("assessments", []).append(review.model_dump(mode="json"))
    return review


def resolve(state, review, command, actor, require):
    require(
        not review["resolution"] and review["version"] == state["active"],
        409,
        "conflict",
    )
    require(review["subject"]["username"] != actor, 403, "denied")
    now = time.time()
    referral = None
    if command.outcome == "revoke":
        require(
            command.grant
            and any(g["number"] == command.grant for g in review["grants"]),
            422,
            "invalid",
        )
        g = state["grants"][command.grant - 1]
        require(
            g["user"] == review["subject"]["username"]
            and g["resource"] == review["resource"]
            and g["status"] == "approved"
            and g["end"] > now,
            409,
            "conflict",
        )
        g.update(status="revoked", revoker=actor)
        g.setdefault("history", []).append(
            dict(action="revoke", user=actor, at=now, review=review["id"])
        )
    elif command.outcome == "change":
        referral = "policies"
    review.update(
        resolution=command.model_dump(),
        resolvedBy=actor,
        resolvedAt=now,
        referral=referral,
    )
    return review
