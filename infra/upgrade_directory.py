"""One-time Keycloak migration for pre-directory local installations.

Run from repository root with the new Compose config and secrets. Requires an
exclusive maintenance window. Never imports or overwrites the existing realm.
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], check=True, **kwargs)


def install():
    import httpx

    key, secret, config = json.load(sys.stdin)
    kc = httpx.Client(base_url="http://keycloak:8080/auth/", trust_env=False)
    token = (
        kc.post(
            "realms/master/protocol/openid-connect/token",
            data=dict(
                grant_type="client_credentials", client_id=key, client_secret=secret
            ),
        )
        .raise_for_status()
        .json()["access_token"]
    )
    kc.headers["Authorization"] = "Bearer " + token

    def find(realm, name):
        return (
            kc.get(f"admin/realms/{realm}/clients", params={"clientId": name})
            .raise_for_status()
            .json()
        )

    temporary = find("master", key)[0]["id"]
    try:
        existing = find("ais", "ais-directory")
        if not existing:
            config["secret"] = os.environ["DIRECTORY_SECRET"]
            kc.post("admin/realms/ais/clients", json=config).raise_for_status()
        current = find("ais", "ais-directory")[0]["id"]
        # Never grant roles to an unrelated pre-existing client.
        actual = (
            kc.get("admin/realms/ais/clients/" + current + "/client-secret")
            .raise_for_status()
            .json()["value"]
        )
        if not secrets.compare_digest(actual, os.environ["DIRECTORY_SECRET"]):
            raise RuntimeError("Directory secret mismatch")
        account = (
            kc.get("admin/realms/ais/clients/" + current + "/service-account-user")
            .raise_for_status()
            .json()["id"]
        )
        resource = find("ais", "realm-management")[0]["id"]
        permission = (
            kc.get(f"admin/realms/ais/clients/{resource}/roles/view-users")
            .raise_for_status()
            .json()
        )
        kc.post(
            f"admin/realms/ais/users/{account}/role-mappings/clients/{resource}",
            json=[permission],
        ).raise_for_status()
    finally:
        kc.delete("admin/realms/master/clients/" + temporary).raise_for_status()
        print("Temporary provisioning client removed")


def run():
    config = next(
        c
        for c in json.loads(Path("infra/realm.json").read_text())["clients"]
        if c["clientId"] == "ais-directory"
    )
    key = "ais-upgrade-" + secrets.token_hex(8)
    secret = secrets.token_hex(32)
    compose("stop", "keycloak")
    try:
        compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "-e",
            "ONETIME",
            "keycloak",
            "bootstrap-admin",
            "service",
            "--client-id",
            key,
            "--client-secret:env",
            "ONETIME",
            "--no-prompt",
            env=dict(os.environ, ONETIME=secret),
        )
    finally:
        compose("up", "--no-deps", "-d", "--wait", "--wait-timeout", "180", "keycloak")
        compose("restart", "gateway")
    code = Path(__file__).read_text().rsplit("if __name__", 1)[0] + "\ninstall()"
    compose(
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "pap-service",
        "python",
        "-c",
        code,
        input=json.dumps([key, secret, config]),
        text=True,
    )


if __name__ == "__main__":
    run()
