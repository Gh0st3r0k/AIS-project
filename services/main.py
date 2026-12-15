import os, json, time, uuid, secrets, hashlib
from typing import Literal
import httpx, jwt
from typing import Annotated
from fastapi import Query, Response
from urllib.parse import urlencode
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.security import HTTPBearer, APIKeyHeader
from fastapi.responses import HTMLResponse
from fastapi.openapi.docs import get_swagger_ui_html
from pydantic import model_validator, BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import create_engine, text
import contracts
import hotel as domain
from seed import extensions, modules, roles, records, rules, bootstrap

env = os.environ
env["no_proxy"] = "localhost,127.0.0.1,keycloak"
service = env["SERVICE"]
prefix = "/api/" + service
realm = "/auth/realms/ais"
iam = "http://keycloak:8080" + realm + "/protocol/openid-connect/"
jwks = jwt.PyJWKClient(iam + "certs", timeout=4)
client = httpx.Client(timeout=7, trust_env=False)


class Error(BaseModel):
    detail: str


app = FastAPI(
    title="AIS " + service,
    version="1.0.0",
    openapi_url=None,
    responses={n: {"model": Error} for n in (401, 403, 404, 409, 503)},
)
if env.get("DOCS") == "true":
    if service == "pap-service":

        @app.get("/developer/", include_in_schema=False, response_class=HTMLResponse)
        def docs_index():
            names = {
                "hotel-api": "Hotel operations",
                "pap-service": "Policy lifecycle and requests",
                "authorization-service": "AuthZEN orchestration",
                "pip-service": "Trusted attributes",
                "audit-service": "Evidence",
            }
            return (
                "<title>AIS developer</title><h1>AIS API 1.0.0</h1><p>Authorize with the matching short-lived app bearer. Internal routes are network-only.</p>"
                + "".join(
                    f'<p><a href="/developer/{k}/docs">{k}</a> — {v}</p>'
                    for k, v in names.items()
                )
            )

    path = "/developer/" + service

    @app.get(path + "/schema", include_in_schema=False)
    def schema():
        return app.openapi()

    @app.get(path + "/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(
            openapi_url=path + "/schema",
            title=service,
            swagger_js_url="/developer/swagger-ui-bundle.js",
            swagger_css_url="/developer/swagger-ui.css",
            swagger_favicon_url="data:,",
        )


def require(ok, code=403, detail="denied"):
    if not ok:
        raise HTTPException(code, detail)


def remote(target, path, key="", data=None, token=""):
    headers = {}
    if key:
        headers["X-Service"] = env[key]
    if token:
        headers["X-Session"] = token
    try:
        url = "http://" + target + (":8000" if ":" not in target else "") + path
        response = client.request(
            "POST" if data is not None else "GET", url, json=data, headers=headers
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "unavailable") from None


internal = APIKeyHeader(name="X-Service", auto_error=False)


def scope(key):
    def verify(value=Depends(internal)):
        require(secrets.compare_digest(value or "", env[key]), 401, "unauthorized")

    return Depends(verify)


def verified_claims(token, audience):
    try:
        claims = jwt.decode(
            token,
            jwks.get_signing_key_from_jwt(token).key,
            algorithms=["RS256"],
            audience=audience,
            issuer=env["ORIGIN"] + realm,
            options={"require": ["exp", "sub", "sid"]},
        )
        require(claims["azp"] == audience, 401, "unauthorized")
        return claims
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(503, "unavailable")
    except (KeyError, jwt.PyJWTError, ValueError):
        raise HTTPException(401, "unauthorized")


def identity(token, audience):
    claims = verified_claims(token, audience)
    try:
        info = client.get(
            iam + "userinfo", headers={"Authorization": "Bearer " + token}
        )
        require(info.status_code < 500, 503, "unavailable")
        require(
            info.status_code == 200 and info.json()["sub"] == claims["sub"],
            401,
            "unauthorized",
        )
        groups = info.json().get("current_roles", [])
        require(isinstance(groups, list), 401, "unauthorized")
        return claims["preferred_username"], groups
    except (httpx.HTTPError, jwt.PyJWKClientConnectionError):
        raise HTTPException(503, "unavailable")
    except (KeyError, jwt.PyJWTError, ValueError):
        raise HTTPException(401, "unauthorized")


if "DATABASE_URL" in env:
    db = create_engine(env["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
    from persistence import migrate, enqueue, register_retry

    migrate(db)

    def save(conn, key, body, initial=False):
        suffix = "nothing" if initial else "update set body=excluded.body"
        conn.execute(
            text(
                "insert into documents values (:k,cast(:v as jsonb)) on conflict(id) do "
                + suffix
            ),
            dict(k=key, v=json.dumps(body)),
        )

    def load(key, conn=None):
        if conn is None:
            with db.begin() as c:
                return load(key, c)
        row = conn.execute(
            text("select body from documents where id=:k for update"), dict(k=key)
        ).scalar()
        require(row is not None, 404, "missing")
        return row


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(request, exc):
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=503, content={"detail": "unavailable"})


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Status(Model):
    ok: bool = True


@app.get("/health", operation_id="health_" + service, tags=["Public readiness"])
def health() -> Status:
    """Check process and owned storage connectivity."""
    if "DATABASE_URL" in env:
        with db.connect() as c:
            c.execute(text("select 1"))
    return Status()


class Entity(Model):
    type: str
    id: str = Field(min_length=1, max_length=64)


class Action(Model):
    name: str


class Evaluation(Model):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "subject": {"type": "user", "id": "reception"},
                    "resource": {"type": "booking", "id": "101"},
                    "action": {"name": "read"},
                    "context": {"at": 1700000000},
                }
            ]
        }
    )
    subject: Entity
    resource: Entity
    action: Action
    context: dict = Field(default_factory=dict)


class Decision(Model):
    decision: bool
    context: dict


class Page(Model):
    page: int = Field(default=1, ge=1, le=100000000)
    size: int = Field(default=25, ge=1, le=100)
    q: str = Field(default="", max_length=128)


class Filters(Page):
    user: str = Field(default="", max_length=128)
    app: Literal["", "admin", "hotel"] = ""
    action: str = Field(default="", max_length=64)
    result: Literal["", "permit", "deny", "error"] = ""
    outcome: Literal["", "completed", "blocked", "conflict", "unknown"] = ""
    since: float = Field(default=0, ge=0, allow_inf_nan=False)
    until: float = Field(default=253402300800, ge=0, allow_inf_nan=False)
    decision: uuid.UUID | None = None


class Event(Model):
    id: str
    user: str
    app: str
    resource: str
    action: str
    result: str
    stages: list[dict]
    timestamp: float
    evidence: dict


class Outcome(Model):
    id: str
    outcome: Literal["completed", "blocked", "conflict"]


if service == "audit-service":

    def append(key, value):
        with db.begin() as c:
            c.execute(
                text("insert into documents values (:k,cast(:v as jsonb))"),
                dict(k=key, v=json.dumps(value)),
            )
        return Status()

    @app.post("/decision", dependencies=[scope("AUDIT")], tags=["Internal audit"])
    def record(event: Event) -> Status:
        """Append a minimized evaluation before enforcement."""
        data = event.model_dump()
        data["stages"].append(dict(name="audit", at=time.time()))
        return append(event.id, data)

    @app.post("/outcome", dependencies=[scope("AUDIT")], tags=["Internal audit"])
    def outcome(value: Outcome) -> Status:
        """Append correlated PEP outcome once."""
        with db.begin() as conn:
            decision = load(value.id, conn)
            require(decision.get("id") == value.id, 404, "missing")
            key = "end-" + value.id
            old = conn.execute(
                text("select body from documents where id=:k"), {"k": key}
            ).scalar()
            if old:
                require(old["outcome"] == value.outcome, 409, "conflict")
            else:
                save(conn, key, dict(outcome=value.outcome, at=time.time()), True)
        return Status()

    @app.get("/history", dependencies=[scope("HISTORY")], tags=["Internal audit"])
    def history(filters: Annotated[Filters, Query()]) -> contracts.History:
        """Filter all stored decisions, including unknown outcomes. Newest first with ID tie-breaker. Bounds use inclusive since and exclusive until."""
        params = filters.model_dump(mode="json")
        params["skip"] = (filters.page - 1) * filters.size
        clauses = [
            "a.id not like 'end-%'",
            "cast(a.body->>'timestamp' as float) >= :since",
            "cast(a.body->>'timestamp' as float) < :until",
        ]
        for field in ("user", "app", "action", "result"):
            if params[field]:
                clauses.append(f"a.body->>'{field}' = :{field}")
        if filters.decision:
            clauses.append("a.id = :decision")
        if filters.outcome:
            clauses.append("coalesce(b.body->>'outcome','unknown') = :outcome")
        if filters.q:
            clauses.append(
                "strpos(lower(cast(a.body as text) || coalesce(cast(b.body as text), '')), lower(:q)) > 0"
            )
        # Count and page share a single PostgreSQL statement snapshot, even for empty pages.
        query = text(
            """with matches as (
            select a.id, a.body, b.body as ending
            from documents a left join documents b on b.id='end-'||a.id where """
            + " and ".join(clauses)
            + """
        ), selected as (
            select * from matches order by cast(body->>'timestamp' as float) desc,id desc limit :size offset :skip
        ) select (select count(*) from matches), body, ending from (select 1) anchor left join selected on true
          order by cast(body->>'timestamp' as float) desc,id desc"""
        )
        with db.connect() as c:
            rows = c.execute(query, params).all()
        return dict(total=rows[0][0], items=[dict(a, end=b) for _, a, b in rows if a])


if service == "pip-service":

    @app.post(
        "/attributes",
        response_model_exclude_none=True,
        dependencies=[scope("PIP")],
        tags=["Trusted context"],
    )
    def attributes(q: Evaluation, x_session: str = Header()) -> contracts.Attributes:
        """Revalidate the session and obtain current domain facts."""
        user, groups = identity(
            x_session, "admin" if q.resource.type == "control" else "hotel"
        )
        require(user == q.subject.id)
        facts = (
            {}
            if q.resource.type in ("control", "hotel-session")
            else remote("hotel-api", "/facts", "FACTS", q.model_dump())
        )
        assigned = [r for r in groups if r in roles]
        preferred = q.context.get("selection")
        active = (
            assigned[0]
            if len(assigned) == 1
            else preferred
            if preferred in assigned
            else ""
        )
        return dict(
            user=user,
            roles=assigned,
            active=active,
            now=time.time(),
            resource=q.resource.type,
            id=q.resource.id,
            action=q.action.name,
            **facts,
        )


if service == "authorization-service":

    @app.post("/access/v1/evaluation", tags=["AuthZEN 1.0"])
    def evaluate(
        q: Evaluation, x_session: str = Header(), key=Depends(internal)
    ) -> Decision:
        """Evaluate one registered PEP operation. A valid deny returns HTTP 200."""
        control = q.resource.type == "control"
        require(
            secrets.compare_digest(key or "", env["PAP" if control else "HOTEL"]), 401
        )
        require(
            q.subject.type == "user"
            and (
                control
                or (
                    q.resource.type == "hotel-session"
                    and q.action.name in ["activate", "enter"]
                )
                or (
                    q.resource.type in modules
                    and q.action.name in ["read", "update", "create", "edit"]
                )
            ),
            422,
            "invalid",
        )
        require(isinstance(q.context.get("at"), (int, float)), 422, "invalid")
        did = str(uuid.uuid4())
        stages = [
            dict(name="pep", at=q.context["at"]),
            dict(name="authzen", at=time.time()),
        ]
        evidence = {}
        result = "error"
        try:
            for name in ["pip", "pap", "opa"]:
                start = time.time()
                if name == "pip":
                    facts = remote(
                        "pip-service", "/attributes", "PIP", q.model_dump(), x_session
                    )
                    evidence.update(
                        {
                            k: v
                            for k, v in facts.items()
                            if k
                            in ["shift", "revision", "rowRevision", "now", "active"]
                        }
                    )
                elif name == "pap":
                    snapshot = remote(
                        "pap-service", "/snapshot?at=" + str(facts["now"]), "SNAPSHOT"
                    )
                    evidence.update(version=snapshot["version"], hash=snapshot["hash"])
                else:
                    batch = q.resource.id == "collection" and q.action.name == "read"
                    if batch:
                        require(isinstance(facts.get("owners"), dict), 503)
                    answer = remote(
                        "pdp-opa:8181",
                        "/v1/data/ais/listing" if batch else "/v1/data/ais/result",
                        data={"input": dict(**facts, **snapshot)},
                    )["result"]
                    require(type(answer["decision"]) is bool, 503)
                    evidence.update(reason=answer["reason"], matched=answer["matched"])
                    result = "permit" if answer["decision"] else "deny"
                stages.append(
                    dict(name=name, at=start, ms=round(1000 * (time.time() - start), 1))
                )
        except (HTTPException, KeyError, ValueError):
            stages.append(dict(name=name, failed=True, at=start))
        event = Event(
            id=did,
            user=q.subject.id,
            app="admin" if control else "hotel",
            resource=q.resource.type + "/" + q.resource.id,
            action=q.action.name,
            result=result,
            stages=stages,
            evidence=evidence,
            timestamp=time.time(),
        )
        remote("audit-service", "/decision", "AUDIT", event.model_dump())
        require(result != "error", 503, "unavailable")
        return Decision(
            decision=result == "permit",
            context={
                "id": did,
                "revision": evidence.get("revision"),
                "stamp": snapshot["stamp"],
                "visible": answer.get("visible", []) if batch else [],
                "hints": answer.get("hints", []) if q.action.name == "enter" else [],
            },
        )

    @app.post("/finish", tags=["Internal PEP"])
    def finish(value: Outcome, key=Depends(internal)) -> Status:
        """Forward a trusted PEP completion signal."""
        require(key in [env["HOTEL"], env["PAP"]], 401)
        remote("audit-service", "/outcome", "AUDIT", value.model_dump())
        return Status()


if service in ("hotel-api", "pap-service"):
    hotel = service == "hotel-api"
    credential = "HOTEL" if hotel else "PAP"

    def session(auth=Depends(HTTPBearer(auto_error=False))):
        require(auth, 401, "unauthorized")
        return identity(auth.credentials, "hotel" if hotel else "admin")[
            0
        ], auth.credentials

    def scope_key(token):
        # Called only after identity verifies signature, live status and required claims.
        sid = verified_claims(token, "hotel" if hotel else "admin")["sid"]
        return "selection-" + hashlib.sha256(sid.encode()).hexdigest()

    def selection(token):
        with db.connect() as c:
            return c.execute(
                text("select body->>'role' from documents where id=:key"),
                dict(key=scope_key(token)),
            ).scalar()

    class Activation(Model):
        role: str = Field(pattern=r"^[a-z]{2,20}$")

    @app.post(prefix + "/session/role", tags=["Session"])
    def activate(value: Activation, actor=Depends(session)) -> Status:
        """Activate one assigned role for this application's current SSO session. PIP verifies live membership. Other roles' explicit denials remain in force."""
        m = check(
            actor, "activate", "hotel-session" if hotel else "control", value.role
        )
        with db.begin() as c:
            save(c, scope_key(actor[1]), dict(role=value.role, at=time.time()))
            enqueue(c, m["id"])
        finish(m["id"])
        return Status()

    class SessionInfo(Model):
        active: str = ""
        demo: bool
        roles: list[str]
        allowed: bool
        capabilities: dict[str, list[str]]

    @app.get(prefix + "/session", tags=["Session"])
    def session_info(auth=Depends(HTTPBearer(auto_error=False))) -> SessionInfo:
        """Return live application roles and the deployment mode for the authenticated subject."""
        require(auth, 401, "unauthorized")
        user, groups = identity(auth.credentials, "hotel" if hotel else "admin")
        assigned = [r for r in groups if r in roles]
        preferred = selection(auth.credentials)
        m = check(
            (user, auth.credentials),
            "enter",
            "hotel-session" if hotel else "control",
            "application",
            True,
        )
        capabilities = {}
        if m:
            for module, action in m["hints"]:
                if module in modules:
                    capabilities.setdefault(module, []).append(action)
            finish(m["id"])
        return SessionInfo(
            allowed=bool(m),
            capabilities=capabilities,
            demo=env["DEMO"] == "true",
            roles=assigned,
            active=assigned[0]
            if len(assigned) == 1
            else preferred
            if preferred in assigned
            else "",
        )

    def finish(did, outcome="completed"):
        try:
            remote(
                "authorization-service",
                "/finish",
                credential,
                dict(id=did, outcome=outcome),
            )
            if outcome == "completed":
                with db.begin() as c:
                    c.execute(
                        text("delete from pending_outcomes where id=:id"), {"id": did}
                    )
        except (HTTPException, SQLAlchemyError):
            print("AUDIT OUTCOME MISSING", did, flush=True)

    register_retry(app, db, finish)

    def check(actor, action, resource="control", key="registry", filtering=False):
        user, token = actor
        payload = dict(
            subject=dict(type="user", id=user),
            resource=dict(type=resource, id=key),
            action=dict(name=action),
            context=dict(at=time.time(), selection=selection(token)),
        )
        answer = remote(
            "authorization-service", "/access/v1/evaluation", credential, payload, token
        )
        meta = answer["context"]
        if answer["decision"] is True:
            return meta
        finish(meta["id"], "blocked")
        if not filtering:
            raise HTTPException(403, meta["id"])


if service == "hotel-api":
    with db.begin() as c:
        save(c, "hotel", dict(rows=records, off=["reception2"], revision=1), True)

        initial = load("hotel", c)
        domain.enrich(initial)
        save(c, "hotel", initial)

    @app.post(
        "/assignment-evidence",
        dependencies=[scope("SHIFT")],
        tags=["Internal governance"],
    )
    def assignment_evidence(value: contracts.Scope) -> contracts.Assignment:
        """Return assignment IDs and shift context for one PAP review. Excludes contact, financial and booking details."""
        require(value.resource in modules, 422, "invalid")
        state = load("hotel")
        return contracts.Assignment(
            revision=state["revision"],
            shift=value.subject not in state["off"]
            if value.subject in domain.staff
            else None,
            ids=sorted(
                r["id"]
                for r in state["rows"].values()
                if r["resource"] == value.resource and r["owner"] == value.subject
            ),
        )

    @app.post("/facts", dependencies=[scope("FACTS")], tags=["Internal PIP"])
    def facts(q: Evaluation) -> contracts.Facts:
        """Read assignment, shift and optimistic concurrency stamp."""
        state = load("hotel")
        if q.action.name == "read" and q.resource.id == "collection":
            return dict(
                owner="",
                owners={
                    r["id"]: r["owner"]
                    for r in state["rows"].values()
                    if r["resource"] == q.resource.type
                },
                shift=q.subject.id not in state["off"],
                revision=state["revision"],
            )
        row = (
            {"owner": ""}
            if q.action.name == "create"
            else state["rows"][q.resource.type + q.resource.id]
        )
        return dict(
            owner=row["owner"],
            rowRevision=row.get("revision"),
            shift=q.subject.id not in state["off"],
            revision=state["revision"],
        )

    Row = domain.Record

    def guard(meta):
        # Last remote check while the hotel revision is locked, before local persistence.
        require(
            remote("pap-service", "/stamp", "SHIFT").get("stamp") == meta["stamp"],
            409,
            "conflict",
        )

    def existing(module, key):
        require(
            module in modules
            and key.isdecimal()
            and module + key in load("hotel")["rows"],
            404,
            "missing",
        )

    @app.post(prefix + "/records/{module}/{key}", tags=["Hotel"])
    def edit_record(
        module: str, key: str, value: domain.Edit, actor=Depends(session)
    ) -> Row:
        """Create at key new or edit at a numeric ID. Requires create or edit for the module. Booking dates cannot overlap in a room. Send the latest revision when editing."""
        require(module == value.details.kind, 422, "invalid")
        if key != "new":
            existing(module, key)
        meta = check(actor, "create" if key == "new" else "edit", module, key)
        try:
            with db.begin() as c:
                state = load("hotel", c)
                require(meta["revision"] == state["revision"], 409, "conflict")
                result = domain.store(state, module, key, value)
                guard(meta)
                save(c, "hotel", state)
                enqueue(c, meta["id"])
        except HTTPException:
            finish(meta["id"], "conflict")
            raise
        finish(meta["id"])
        return result

    @app.get(prefix + "/records/{module}", tags=["Hotel"])
    def listing(
        module: str,
        filters: Annotated[Page, Query()],
        response: Response,
        actor=Depends(session),
    ) -> list[Row]:
        """OPA evaluates each ID in one collection decision. Search and page only visible rows in ascending ID order. X-Total-Count excludes hidden records."""
        require(module in modules, 404, "missing")
        meta = check(actor, "read", module, "collection", True)
        visible = []
        if meta:
            state = load("hotel")
            if meta["revision"] != state["revision"]:
                finish(meta["id"], "conflict")
                raise HTTPException(409, "conflict")
            for key in sorted(meta["visible"], key=int):
                row = state["rows"][module + key]
                if (
                    not filters.q
                    or filters.q.casefold()
                    in json.dumps(row, ensure_ascii=False).casefold()
                ):
                    visible.append(row)
            finish(meta["id"])
        response.headers["X-Total-Count"] = str(len(visible))
        start = (filters.page - 1) * filters.size
        return visible[start : start + filters.size]

    @app.get(prefix + "/records/{module}/{key}", tags=["Hotel"])
    def detail(module: str, key: str, actor=Depends(session)) -> Row:
        """Read one authorized record."""
        existing(module, key)
        m = check(actor, "read", module, key)
        state = load("hotel")
        require(m["revision"] == state["revision"], 409, "conflict")
        finish(m["id"])
        return state["rows"][module + key]

    states = dict(
        booking=["reserved", "arrived", "departed", "cancelled"],
        profile=["active", "archived"],
        roster=["shift", "off"],
        room=["available", "occupied"],
        invoice=["unpaid", "paid"],
        incident=["open", "done"],
        cleaning=["open", "done"],
    )

    class Change(Model):
        status: str
        revision: int

    @app.put(prefix + "/records/{module}/{key}", tags=["Hotel"])
    def update(module: str, key: str, value: Change, actor=Depends(session)) -> Status:
        """Apply a validated status change if authorization context is unchanged."""
        existing(module, key)
        require(module in states, 422, "invalid")
        require(value.status in states[module], 422, "invalid")
        m = check(actor, "update", module, key)
        with db.begin() as c:
            state = load("hotel", c)
            row = state["rows"][module + key]
            if m["revision"] != state["revision"] or row["revision"] != value.revision:
                finish(m["id"], "conflict")
                raise HTTPException(409, "conflict")
            try:
                domain.change_status(state, row, value.status)
                guard(m)
            except HTTPException:
                finish(m["id"], "conflict")
                raise
            save(c, "hotel", state)
            enqueue(c, m["id"])
        finish(m["id"])
        return Status()

    def shift(active: bool) -> Status:
        """Set the synthetic receptionist shift in demo deployments."""
        require(env["DEMO"] == "true", 404)
        with db.begin() as c:
            state = load("hotel", c)
            domain.set_shift(state, "reception", active)
            save(c, "hotel", state)
        return Status()

    if env["DEMO"] == "true":
        app.post(
            "/shift/{active}", dependencies=[scope("SHIFT")], tags=["Internal shift"]
        )(shift)

if service == "pap-service":
    with db.begin() as c:
        save(
            c,
            "registry",
            dict(
                active=1,
                versions=[
                    dict(rules=rules, author="seed", status="active", at=time.time())
                ],
                grants=[],
                reviews=[],
            ),
            True,
        )

    def stamp(data, now):
        version = data["active"]
        rules = data["versions"][version - 1]["rules"]
        valid = [
            r["key"]
            for r in rules
            if r.get("validFrom", 0) <= now < r.get("validUntil", 253402300800)
        ]
        grants = [
            (i, g["status"])
            for i, g in enumerate(data["grants"])
            if g["start"] <= now < g["end"]
        ]
        return hashlib.sha256(json.dumps([version, valid, grants]).encode()).hexdigest()

    @app.get("/stamp", dependencies=[scope("SHIFT")], tags=["Internal policy"])
    def policy_stamp() -> contracts.Stamp:
        """Check active policy and time-dependent grant state without exposing rules or identities."""
        return dict(stamp=stamp(load("registry"), time.time()))

    @app.get(
        "/snapshot",
        response_model_exclude_none=True,
        dependencies=[scope("SNAPSHOT")],
        tags=["Internal policy"],
    )
    def snapshot(at: float | None = None) -> contracts.Snapshot:
        """Read a single committed version with current scoped grants."""
        data = load("registry")
        selected = (
            data["versions"][data["active"] - 1]["rules"] + extensions + bootstrap
        )
        digest = hashlib.sha256(
            json.dumps(selected, sort_keys=True).encode()
        ).hexdigest()
        with db.begin() as c:
            save(c, "bundle-" + digest, {"rules": selected}, True)
        return dict(
            version=data["active"],
            stamp=stamp(data, at if at is not None else time.time()),
            rules=selected,
            hash=digest,
            grants=[
                {k: v for k, v in g.items() if k != "reason"} for g in data["grants"]
            ],
        )

    @app.get(
        prefix + "/bundles/{digest}", tags=["Audit"], response_model_exclude_none=True
    )
    def historical_rules(
        digest: str, actor=Depends(session)
    ) -> list[contracts.StoredRule]:
        """Read the exact rule bundle by evaluated SHA-256 digest. Missing older snapshots return 404."""
        m = check(actor, "events", key=digest[:64] or "unknown")
        require(
            len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest),
            404,
            "missing",
        )
        result = load("bundle-" + digest)
        finish(m["id"])
        return result["rules"]

    @app.get(prefix + "/registry", response_model_exclude_none=True, tags=["Policy"])
    def registry(actor=Depends(session)) -> contracts.Registry:
        """Inspect policy history, requests and reviews."""
        m = check(actor, "registry")
        data = load("registry")
        finish(m["id"])
        return data

    @app.get(prefix + "/events", tags=["Audit"])
    def events(
        filters: Annotated[Filters, Query()], response: Response, actor=Depends(session)
    ) -> list[contracts.Trace]:
        """Search the entire stored history. Exact filters combine with literal substring q, inclusive since and exclusive until. X-Total-Count counts all matches. A null end means unknown."""
        m = check(actor, "events")
        data = remote(
            "audit-service",
            "/history?"
            + urlencode(filters.model_dump(exclude_none=True, exclude_defaults=True)),
            "HISTORY",
        )
        response.headers["X-Total-Count"] = str(data["total"])
        finish(m["id"])
        return data["items"]

    @app.get(prefix + "/workflow", response_model_exclude_none=True, tags=["Requests"])
    def own(actor=Depends(session)) -> list[contracts.Request]:
        """Read the current applicant's requests."""
        m = check(actor, "own")
        data = [g for g in load("registry")["grants"] if g["user"] == actor[0]]
        finish(m["id"])
        return data

    if env["DEMO"] == "true":

        @app.post(prefix + "/demo/{active}", tags=["Demo"])
        def demo(active: bool, actor=Depends(session)) -> Status:
            """Change reception shift as a dedicated demo operator."""
            m = check(actor, "demo")
            remote("hotel-api", "/shift/" + str(active), "SHIFT", {})
            finish(m["id"])
            return Status()

    class Rule(Model):
        role: Literal[
            "guest", "reception", "finance", "housekeeping", "maintenance", "manager"
        ]
        resource: Literal[
            "booking",
            "stay",
            "invoice",
            "incident",
            "room",
            "cleaning",
            "profile",
            "roster",
        ]
        action: Literal["read", "update", "create", "edit"]
        effect: Literal["permit", "deny"]
        condition: Literal["always", "shift", "assigned", "assignedShift"]
        validFrom: int = Field(default=0, ge=0, le=253402300799)
        validUntil: int = Field(default=253402300800, gt=0, le=253402300800)

        @model_validator(mode="after")
        def validate_rule(self):
            if self.validFrom >= self.validUntil:
                raise ValueError("invalid interval")
            if self.resource == "stay" and self.action != "read":
                raise ValueError("read only")
            if self.resource == "roster" and self.action not in ("read", "update"):
                raise ValueError("unknown roster action")
            if self.action == "create" and self.condition.startswith("assigned"):
                raise ValueError("no prior assignment")
            return self

    class Probe(Model):
        rule: Rule
        shift: bool
        assigned: bool
        expected: bool

    def simulate(version, rule, shift, assigned, now):
        facts = dict(
            roles=[rule.role],
            resource=rule.resource,
            action=rule.action,
            shift=shift,
            user="test",
            owner="test" if assigned else "other",
            rules=version["rules"] + extensions,
            grants=[],
            now=now,
        )
        response = remote(
            "pdp-opa:8181", "/v1/data/ais/result", data={"input": facts}
        ).get("result", {})
        require(type(response.get("decision")) is bool, 503, "unavailable")
        return response

    def verify_cases(version, now):
        for case in version.get("cases", []):
            probe = Probe.model_validate(case)
            verdict = simulate(version, probe.rule, probe.shift, probe.assigned, now)
            require(verdict["decision"] == probe.expected, 409, "conflict")

    class Workflow(Model):
        action: Literal[
            "request",
            "approve",
            "reject",
            "revoke",
            "draft",
            "submit",
            "publish",
            "rollback",
            "review",
            "simulate",
        ]
        kind: Literal["policy", "grant"] = "policy"
        number: int = Field(default=1, ge=1)
        rule: Rule | None = None
        reason: str = Field(default="", max_length=200)
        seconds: int = Field(default=60, ge=10, le=3600)
        id: domain.Key = "101"
        shift: bool = True
        assigned: bool = True
        editVersion: int = Field(default=0, ge=0)
        editRevision: int = Field(default=0, ge=0)
        replaceKey: str = Field(default="", max_length=40)
        expected: bool | None = None

    @app.post(
        prefix + "/workflow", response_model_exclude_none=True, tags=["Administration"]
    )
    def workflow(w: Workflow, actor=Depends(session)) -> contracts.WorkflowResult:
        """Submit a lifecycle transition. Numbers are one-based immutable history positions."""
        user = actor[0]
        action = w.action
        m = check(actor, action, key=w.kind + "-" + str(w.number))
        result = {}
        with db.begin() as c:
            data = load("registry", c)
            versions = data["versions"]
            grants = data["grants"]
            current = versions[data["active"] - 1]
            now = time.time()
            if action == "request":
                require(
                    w.rule
                    and w.reason.strip()
                    and w.rule.action in ["read", "update"]
                    and w.rule.resource != "roster",
                    422,
                    "invalid",
                )
                grants.append(
                    dict(
                        user=user,
                        id=w.id,
                        resource=w.rule.resource,
                        action=w.rule.action,
                        reason=w.reason,
                        start=now,
                        end=now + w.seconds,
                        status="pending",
                    )
                )
            elif action == "draft":
                require(w.rule, 422, "invalid")
                if w.editVersion:
                    require(w.editVersion <= len(versions), 404, "missing")
                    draft = versions[w.editVersion - 1]
                    require(
                        draft["status"] == "draft"
                        and draft["author"] == user
                        and draft.get("revision", 0) == w.editRevision,
                        409,
                        "conflict",
                    )
                else:
                    draft = dict(
                        author=user,
                        status="draft",
                        rules=list(current["rules"]),
                        base=data["active"],
                        revision=0,
                    )
                    versions.append(draft)
                replacement = w.rule.model_dump()
                if w.replaceKey:
                    target = next(
                        (
                            i
                            for i, r in enumerate(draft["rules"])
                            if r["key"] == w.replaceKey
                        ),
                        None,
                    )
                    require(target is not None, 404, "missing")
                    draft["rules"][target] = dict(**replacement, key=w.replaceKey)
                else:
                    draft["rules"].append(
                        dict(**replacement, key="r-" + uuid.uuid4().hex[:12])
                    )
                draft.update(at=now, revision=draft.get("revision", 0) + 1)
                result = {"version": w.editVersion or len(versions)}
            elif action == "review":
                require(w.reason.strip(), 422, "invalid")
                data["reviews"].append(
                    dict(at=now, user=user, reason=w.reason, version=data["active"])
                )
            elif w.kind == "grant":
                require(w.number <= len(grants), 404, "missing")
                g = grants[w.number - 1]
                require(g["user"] != user)
                require(
                    (
                        action in ["approve", "reject"]
                        and g["status"] == "pending"
                        and now < g["end"]
                    )
                    or (
                        action == "revoke"
                        and g["status"] == "approved"
                        and now < g["end"]
                    ),
                    409,
                    "conflict",
                )
                g.update(
                    status={
                        "approve": "approved",
                        "reject": "rejected",
                        "revoke": "revoked",
                    }[action],
                    **({"revoker": user} if action == "revoke" else {"approver": user}),
                )
                g.setdefault("history", []).append(
                    dict(action=action, at=now, user=user)
                )
            else:
                require(w.number <= len(versions), 404, "missing")
                v = versions[w.number - 1]
                if action == "simulate":
                    require(w.rule, 422, "invalid")
                    result = simulate(v, w.rule, w.shift, w.assigned, now)
                    result.update(version=w.number, at=now, simulation=True)
                    if w.expected is not None:
                        require(
                            v["status"] == "draft" and v["author"] == user,
                            409,
                            "conflict",
                        )
                        case = Probe(
                            rule=w.rule,
                            shift=w.shift,
                            assigned=w.assigned,
                            expected=w.expected,
                        ).model_dump()
                        cases = v.setdefault("cases", [])
                        cases[:] = [
                            c
                            for c in cases
                            if c["rule"] != case["rule"]
                            or (c["shift"], c["assigned"]) != (w.shift, w.assigned)
                        ]
                        require(len(cases) < 32, 409, "conflict")
                        cases.append(case)
                        result["passed"] = w.expected == result["decision"]
                elif action in ["approve", "reject"]:
                    require(user != v["author"])
                    require(v["status"] == "pending", 409, "conflict")
                    v.update(
                        status="approved" if action == "approve" else "rejected",
                        approver=user,
                    )
                elif action == "submit":
                    require(
                        v["status"] == "draft" and user == v["author"], 409, "conflict"
                    )
                    verify_cases(v, now)
                    # Regression checks against the actual candidate, independent of user input.
                    for test_role, expected in [("guest", True), ("auditor", False)]:
                        probe = dict(
                            roles=[test_role],
                            resource="stay",
                            action="read",
                            user="test",
                            owner="test",
                            shift=True,
                            rules=v["rules"] + extensions,
                            grants=[],
                        )
                        check_result = remote(
                            "pdp-opa:8181", "/v1/data/ais/result", data={"input": probe}
                        )
                        require(
                            check_result.get("result", {}).get("decision") is expected,
                            409,
                            "conflict",
                        )
                    v.update(status="pending", tested=now)
                elif action in ["publish", "rollback"]:
                    require(
                        (
                            action == "publish"
                            and v["status"] == "approved"
                            and v["base"] == data["active"]
                        )
                        or (action == "rollback" and v["status"] == "archived"),
                        409,
                        "conflict",
                    )
                    verify_cases(v, now)
                    current["status"] = "archived"
                    if action == "rollback":
                        v = dict(rules=v["rules"], author=user, source=w.number)
                        versions.append(v)
                    v.update(status="active", at=now)
                    data["active"] = len(versions) if action == "rollback" else w.number
                else:
                    raise HTTPException(409, "conflict")
            save(c, "registry", data)
            enqueue(c, m["id"])
        finish(m["id"])
        return result

    import governance as gov
    from directory import directory
    from uuid import UUID

    @app.get(prefix + "/governance", tags=["Governance"])
    def governance(actor=Depends(session)) -> gov.Overview:
        """Read the IAM directory, scoped reviews, findings and readiness as manager, auditor or policy author. Rules are candidates, not an effective-access assertion."""
        m = check(actor, "governance")
        people = directory()
        data = load("registry")
        health = service_summary()
        health["keycloak"] = True
        finish(m["id"])
        return gov.Overview(
            users=people,
            catalog=gov.catalog(),
            reviews=data.get("assessments", []),
            reports=data.get("reports", []),
            services=health,
            version=data["active"],
        )

    @app.get(prefix + "/services", tags=["Governance"])
    def service_status(actor=Depends(session)) -> gov.Operations:
        """Show the integration owner the service checks and application catalog without identity or review records."""
        m = check(actor, "services")
        result = gov.Operations(services=service_summary(), catalog=gov.catalog())
        finish(m["id"])
        return result

    def service_summary():
        health = {}
        for service_name in (
            "hotel-api",
            "pip-service",
            "authorization-service",
            "audit-service",
            "pdp-opa:8181",
        ):
            try:
                remote(service_name, "/health")
                healthy = True
            except HTTPException:
                healthy = False
            health[service_name.split(":")[0]] = healthy
        # The authenticated check already read PAP storage and called UserInfo.
        health.update({"pap-service": True, "keycloak": True})
        return health

    @app.post(prefix + "/reviews", tags=["Governance"])
    def open_review(value: gov.Scope, actor=Depends(session)) -> gov.Review:
        """Manager opens a scoped review of IAM roles, candidate rights and time-bound grants against the current version."""
        m = check(actor, "review", key=value.resource)
        person = next((x for x in directory() if x.username == value.subject), None)
        require(person and value.resource in modules, 422, "invalid")
        assignment = remote(
            "hotel-api", "/assignment-evidence", "SHIFT", value.model_dump()
        )
        with db.begin() as c:
            data = load("registry", c)
            result = gov.create(data, person, value.resource, actor[0], assignment)
            save(c, "registry", data)
            enqueue(c, m["id"])
        finish(m["id"])
        return result

    @app.post(prefix + "/reviews/{review_id}", tags=["Governance"])
    def resolve_review(
        review_id: UUID, value: gov.Resolution, actor=Depends(session)
    ) -> gov.Review:
        """Manager closes another user's open review once. Revoke removes a scoped active grant, change refers a recommendation to policy management."""
        m = check(actor, "review", key=str(review_id))
        with db.begin() as c:
            data = load("registry", c)
            review = next(
                (x for x in data.get("assessments", []) if x["id"] == str(review_id)),
                None,
            )
            require(review, 404, "missing")
            result = gov.resolve(data, review, value, actor[0], require)
            save(c, "registry", data)
            enqueue(c, m["id"])
        finish(m["id"])
        return result

    @app.post(prefix + "/findings", tags=["Audit"])
    def record_finding(value: gov.Finding, actor=Depends(session)) -> gov.Report:
        """Auditor records a finding against a stored decision. Preserves evidence and refers remediation without changing permissions."""
        m = check(actor, "finding", key=str(value.decision))
        items = remote(
            "audit-service", "/history?decision=" + str(value.decision), "HISTORY"
        )["items"]
        evidence = items[0] if items else None
        require(evidence, 404, "missing")
        report = gov.Report(
            **value.model_dump(), actor=actor[0], at=time.time(), evidence=evidence
        )
        with db.begin() as c:
            data = load("registry", c)
            data.setdefault("reports", []).append(report.model_dump(mode="json"))
            save(c, "registry", data)
            enqueue(c, m["id"])
        finish(m["id"])
        return report


from documentation import document

document(app, service)
