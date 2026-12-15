"""Public and internal response shapes. Integer timestamps use UTC Unix seconds."""

from typing import Literal
from pydantic import BaseModel, ConfigDict
from governance import Review, Report, Assignment, Scope


class Facts(BaseModel):
    owner: str
    shift: bool
    revision: int


class Attributes(BaseModel):
    active: str = ""
    user: str
    roles: list[str]
    now: float
    resource: str
    id: str
    action: str
    owner: str | None = None
    shift: bool | None = None
    revision: int | None = None


class StoredRule(BaseModel):
    role: str
    resource: str
    action: str
    condition: str
    effect: Literal["permit", "deny"]
    key: str
    validFrom: int | None = None
    validUntil: int | None = None


class Grant(BaseModel):
    user: str
    id: str
    resource: str
    action: str
    start: float
    end: float
    status: Literal["pending", "approved", "rejected", "revoked"]
    approver: str | None = None
    revoker: str | None = None
    history: list[dict] | None = None


class Request(Grant):
    reason: str


class Version(BaseModel):
    model_config = ConfigDict(extra="allow")
    author: str
    rules: list[StoredRule]
    status: str
    at: float
    base: int | None = None
    revision: int | None = None
    approver: str | None = None
    cases: list[dict] | None = None


class Registry(BaseModel):
    active: int
    versions: list[Version]
    grants: list[Request]
    reviews: list[dict]
    assessments: list[Review] = []
    reports: list[Report] = []


class Snapshot(BaseModel):
    version: int
    hash: str
    rules: list[StoredRule]
    grants: list[Grant]


class Trace(BaseModel):
    id: str
    user: str
    app: str
    resource: str
    action: str
    result: Literal["permit", "deny", "error"]
    stages: list[dict]
    timestamp: float
    evidence: dict
    end: dict | None


class WorkflowResult(BaseModel):
    decision: bool | None = None
    reason: str | None = None
    matched: list[str] | None = None
    version: int | None = None
    simulation: bool | None = None
    passed: bool | None = None
    at: float | None = None
