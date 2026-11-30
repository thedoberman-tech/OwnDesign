"""API journey against a deployed backend. Run from backend/: PYTHONPATH=. uv run python ../deploy/journey.py <backend-url>.

Creates two throwaway users (designer, other designer), checks studio creation, a client project, and that
the other user cannot see it, then deletes everything it made. Prints statuses only, never tokens.
"""

import sys
import uuid

import httpx
from supabase import create_client

from app.db import settings

BACK = sys.argv[1].rstrip("/")
s = settings()
admin = create_client(s.supabase_url, s.supabase_secret_key)
made = []


def user(prefix):
    email = f"{prefix}-{uuid.uuid4().hex[:10]}@owndesign-test.example.com"
    password = uuid.uuid4().hex + "Aa1!"
    made.append(admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user.id)
    token = create_client(s.supabase_url, s.supabase_publishable_key).auth.sign_in_with_password(
        {"email": email, "password": password}).session.access_token
    return {"Authorization": f"Bearer {token}"}


failed = 0


def check(name, ok):
    global failed
    print(("ok    " if ok else "FAIL  ") + name)
    failed |= not ok


try:
    a, b = user("journey-a"), user("journey-b")
    with httpx.Client(base_url=BACK, timeout=30) as http:
        r = http.get("/v1/me", headers=a)
        check(f"GET /v1/me as a signed-in user -> {r.status_code}", r.status_code == 200)
        r = http.post("/v1/studios", headers=a, json={"name": "Journey Studio"})
        check(f"POST /v1/studios -> {r.status_code}", r.status_code == 201)
        studio = r.json()["data"]["id"]
        r = http.post("/v1/projects", headers=b, json={"studio_id": studio, "name": "Journey flat", "property_type": "existing"})
        check(f"client creates a project in the studio -> {r.status_code}", r.status_code == 201)
        project = r.json()["data"]["id"]
        r = http.get("/v1/projects", headers=a, params={"studio_id": studio})
        check("studio member sees the client's project", project in [p["id"] for p in r.json()["data"]])
        c = user("journey-c")
        r = http.get(f"/v1/projects/{project}", headers=c)
        check(f"an unrelated user cannot read the project -> {r.status_code}", r.status_code in (403, 404))
        r = http.post("/v1/studios", headers=a, json={"name": "x" * 500})
        check(f"oversized studio name is refused -> {r.status_code}", r.status_code == 422)
finally:
    if made:
        owned = admin.table("studio_memberships").select("studio_id").in_("user_id", made).execute().data
        if owned:
            admin.table("studios").delete().in_("id", [row["studio_id"] for row in owned]).execute()
        for user_id in made:
            admin.auth.admin.delete_user(user_id)
        print(f"cleaned up {len(made)} test users")
sys.exit(failed)
