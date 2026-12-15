"""Disposable Linux QA project only. This stops Keycloak before login and restores the role afterwards."""

import json
import os
import secrets
import subprocess
from browser import login, origin, sync_playwright

# Keep admin traffic inside Compose. No credential appears in arguments or logs.
ADMIN = """
import httpx, json, sys
key,secret,operation=json.load(sys.stdin)
client=httpx.Client(base_url='http://keycloak:8080/auth/',trust_env=False)
access=client.post('realms/master/protocol/openid-connect/token',data=dict(grant_type='client_credentials',client_id=key,client_secret=secret)).raise_for_status().json()
client.headers['Authorization']='Bearer '+access['access_token']
if operation=='cleanup':
    temporary=client.get('admin/realms/master/clients',params=dict(clientId=key)).raise_for_status().json()
    assert len(temporary)==1 and temporary[0]['clientId']==key
    client.delete('admin/realms/master/clients/'+temporary[0]['id']).raise_for_status()
else:
    users=client.get('admin/realms/ais/users',params={'username':'reception','exact':'true'}).raise_for_status().json()
    assert len(users)==1 and users[0]['username']=='reception'
    role=client.get('admin/realms/ais/roles/reception').raise_for_status().json()
    path='admin/realms/ais/users/'+users[0]['id']+'/role-mappings/realm'
    client.request(operation,path,json=[role]).raise_for_status()
"""


def compose(*args, **kwargs):
    subprocess.run(["docker", "compose", *args], check=True, **kwargs)


def test_live_iam():
    if not os.environ.get("COMPOSE_PROJECT_NAME", "").startswith("ais-qa"):
        raise RuntimeError(
            "Use a disposable ais-qa project with the original synthetic reception account"
        )
    key = "qa-" + secrets.token_hex(12)
    secret = secrets.token_hex(32)

    def admin(op):
        compose(
            "exec",
            "-T",
            "pap-service",
            "python",
            "-c",
            ADMIN,
            input=json.dumps([key, secret, op]),
            text=True,
        )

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
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path="/usr/bin/chromium", args=["--no-sandbox"]
            )
            p = login(browser, "reception", "hotel")
            headers = p.headers.copy()

            def read():
                return p.request.get(
                    origin + "/api/hotel-api/records/booking/101", headers=headers
                ).status

            assert read() == 200
            try:
                admin("DELETE")
                denied = read()
                assert denied == 403, denied
            finally:
                admin("POST")
            assert read() == 200
            print("same token 200, 403, 200 after IAM changes")
    finally:
        admin("cleanup")
        print("temporary QA client removed")


if __name__ == "__main__":
    test_live_iam()
