"""Read-only Keycloak realm directory. Return only synthetic logins and assigned AIS roles."""

from os import environ
from fastapi import HTTPException
import httpx
from pydantic import BaseModel
from seed import roles


class Person(BaseModel):
    username: str
    enabled: bool
    roles: list[str]


def directory():
    try:
        with httpx.Client(
            base_url="http://keycloak:8080/auth/", timeout=4, trust_env=False
        ) as kc:
            token = (
                kc.post(
                    "realms/ais/protocol/openid-connect/token",
                    data={
                        "grant_type": "client_credentials",
                        "client_id": "ais-directory",
                        "client_secret": environ["DIRECTORY_SECRET"],
                    },
                )
                .raise_for_status()
                .json()["access_token"]
            )
            kc.headers["Authorization"] = "Bearer " + token
            base = "admin/realms/ais/users"
            users = kc.get(base, params={"max": 51}).raise_for_status().json()
            if len(users) > 50:
                raise HTTPException(503, "unavailable")
            results = []
            for user in users:
                if user.get("serviceAccountClientId"):
                    continue
                assigned = (
                    kc.get(base + "/" + user["id"] + "/role-mappings/realm/composite")
                    .raise_for_status()
                    .json()
                )
                results.append(
                    Person(
                        username=user["username"],
                        enabled=user["enabled"],
                        roles=sorted(r["name"] for r in assigned if r["name"] in roles),
                    )
                )
            return results
    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(503, "unavailable") from None
