"""One keyed contract per handler. Fail at startup if a handler lacks documentation."""

from fastapi.routing import APIRoute
from hashlib import sha256

did = "73f124a8-1495-4db4-b09a-942e77e73014"
now = 1800000000
query = dict(
    subject=dict(type="user", id="reception"),
    resource=dict(type="booking", id="101"),
    action=dict(name="read"),
    context=dict(at=now),
)
facts = dict(owner="guest", shift=True, revision=1)
rule = dict(
    role="reception",
    resource="booking",
    action="read",
    condition="shift",
    effect="permit",
)
stored = dict(rule, key="1")
digest = sha256(b"example").hexdigest()
row = dict(
    resource="booking",
    id="101",
    owner="guest",
    status="reserved",
    revision=1,
    details=dict(
        kind="booking",
        profileId="101",
        roomId="101",
        arrival="2027-04-04",
        departure="2027-04-06",
    ),
)
event = dict(
    id=did,
    user="reception",
    app="hotel",
    resource="booking/101",
    action="read",
    result="permit",
    timestamp=now,
    evidence=dict(version=1, hash=digest, matched=["1"], reason="matched"),
    stages=[dict(name=k, at=now) for k in ["pep", "authzen", "pip", "pap", "opa"]],
)
trace = dict(event, end=dict(outcome="completed", at=now))
outcome = dict(id=did, outcome="completed")
ok = dict(ok=True)
person = dict(username="reception", enabled=True, roles=["reception"])
review = dict(
    id=did,
    at=now,
    openedBy="manager",
    subject=person,
    resource="booking",
    version=1,
    rules=[stored],
    grants=[],
)
resolution = dict(outcome="keep", justification="Reception duties confirmed")
finding = dict(
    decision=did,
    finding="Review weekend access",
    recommendation="Confirm duty roster",
    refer="reviews",
)
grant = dict(
    user="reception",
    resource="booking",
    action="read",
    id="101",
    start=now,
    end=now + 120,
    status="pending",
    reason="Cover late arrival",
)
# Handler, permission, synthetic body and response. Scope descriptions are also used by the inventory check.
metadata = {
    "assignment_evidence": (
        "PAP hotel integration credential",
        dict(subject="housekeeping", resource="cleaning"),
        dict(ids=["101"], shift=True, revision=1),
    ),
    "historical_rules": (
        "Control events, scoped policy, manager or auditor",
        None,
        [stored],
    ),
    "service_status": (
        "Control services, integration administrator only",
        None,
        dict(services={"hotel-api": True}, catalog={"stay": ["read"]}),
    ),
    "health": ("Public process probe", None, ok),
    "activate": (
        "Activate only a live IAM role assigned to this subject",
        dict(role="reception"),
        ok,
    ),
    "session_info": (
        "Signed-in user, own identity only",
        None,
        dict(
            demo=False,
            roles=["reception"],
            active="reception",
            allowed=True,
            capabilities={"booking": ["read", "update"]},
        ),
    ),
    "edit_record": (
        "Hotel create on new, edit on numeric ID. Requires the current revision when editing",
        dict(details=row["details"], revision=0),
        dict(row, id="103"),
    ),
    "listing": (
        "Hotel read per record. OPA filters before search, count and pagination",
        None,
        [row],
    ),
    "detail": ("Hotel read on the exact record", None, row),
    "update": (
        "Hotel update on the exact record. Booking check-in and departure also change room occupancy",
        dict(status="arrived", revision=1),
        ok,
    ),
    "facts": ("PIP domain reader", query, facts),
    "shift": ("PAP demo control credential", None, ok),
    "policy_stamp": (
        "Hotel integration credential, internal only",
        None,
        dict(stamp=digest),
    ),
    "snapshot": (
        "Orchestrator snapshot reader",
        None,
        dict(stamp=digest, version=1, hash=digest, rules=[stored], grants=[]),
    ),
    "registry": (
        "Control registry for policy, manager or auditor",
        None,
        dict(
            active=1,
            versions=[dict(author="seed", at=now, status="active", rules=[stored])],
            grants=[],
            reviews=[],
        ),
    ),
    "events": (
        "Control events for policy, manager or auditor. All stored decisions, null end means unknown",
        None,
        [trace],
    ),
    "own": (
        "Control own for requesters, scoped to authenticated username",
        None,
        [grant],
    ),
    "demo": ("Control demo, dedicated demo operator only", None, ok),
    "workflow": (
        "Control action from the command. Requesters request, policy authors draft, simulate, submit, publish or restore, managers independently approve, reject, revoke or review. Grant duration starts at request time. Simulations never activate rules",
        dict(action="draft", rule=rule),
        dict(version=2),
    ),
    "governance": (
        "Control governance, policy author, manager or auditor",
        None,
        dict(
            users=[person],
            catalog={"booking": ["read", "update", "create", "edit"]},
            services={"hotel-api": True},
            reviews=[],
            reports=[],
            version=1,
        ),
    ),
    "open_review": (
        "Control review, manager only",
        dict(subject="reception", resource="booking"),
        review,
    ),
    "resolve_review": (
        "Control review, independent manager, current policy version",
        resolution,
        dict(review, resolution=resolution, resolvedBy="manager", resolvedAt=now),
    ),
    "record_finding": (
        "Control finding, auditor only",
        finding,
        dict(finding, actor="auditor", at=now, evidence=trace),
    ),
    "evaluate": (
        "Registered hotel or PAP PEP plus X-Session for the matching client. Audits before returning the decision",
        query,
        dict(decision=True, context=dict(id=did, revision=1)),
    ),
    "finish": ("Registered hotel or PAP PEP", outcome, ok),
    "attributes": (
        "Orchestrator context credential plus X-Session for the evaluated subject",
        query,
        dict(
            facts,
            user="reception",
            roles=["reception"],
            now=now,
            resource="booking",
            id="101",
            action="read",
        ),
    ),
    "record": ("Orchestrator audit writer", event, ok),
    "outcome": (
        "Orchestrator audit writer. Identical retries are idempotent",
        outcome,
        ok,
    ),
    "history": ("PAP audit reader", None, dict(total=1, items=[trace])),
}


def document(app, service):
    for r in app.routes:
        if not isinstance(r, APIRoute) or not r.include_in_schema:
            continue
        permission, body, response = metadata[r.name]
        r.operation_id = service.replace("-", "_") + "_" + r.name
        r.summary = r.name.replace("_", " ").capitalize() + " · " + service
        scheme = (
            "Public"
            if r.name == "health"
            else (
                "OIDC authorization code with PKCE, short-lived "
                + ("hotel" if service == "hotel-api" else "admin")
                + " bearer"
                if r.path.startswith("/api/")
                else "Internal Docker network, X-Service required"
            )
        )
        r.description += f"\n\n{scheme}. Required permission — {permission}. Timestamps are UTC Unix seconds."
        r.openapi_extra = {"x-permission": permission}
        if r.name == "health":
            r.openapi_extra["security"] = []
        r.responses[200] = {
            "description": "Successful operation",
            "content": {"application/json": {"example": response}},
        }
        if r.name in ("listing", "events"):
            r.responses[200]["headers"] = {
                "X-Total-Count": {
                    "description": "Authorized matches before pagination",
                    "schema": {"type": "integer", "minimum": 0},
                }
            }
        if body is not None:
            r.openapi_extra["requestBody"] = {
                "content": {"application/json": {"example": body}}
            }
        for code, desc in {
            401: "Missing, expired or invalid credential",
            403: "Access denied by policy or scope",
            404: "Resource unavailable",
            409: "Stale revision, invalid transition or failed policy test",
            503: "Required dependency unavailable. Access fails closed",
        }.items():
            r.responses[code]["description"] = desc
