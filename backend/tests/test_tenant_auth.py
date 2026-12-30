import uuid
from fastapi.testclient import TestClient

def test_tenant_registration_and_login(client: TestClient):
    """Test full registration and login flow for a tenant."""
    test_email = f"owner_{uuid.uuid4().hex[:6]}@example.com"
    reg_payload = {
        "business_name": "Apex Retail",
        "email": test_email,
        "password": "Password123!",
        "plan_tier": "starter"
    }

    # 1. Register Tenant
    reg_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201, reg_resp.text
    reg_data = reg_resp.json()

    assert "access_token" in reg_data
    tenant_id = reg_data["tenant_id"]
    assert tenant_id.startswith("ten_")
    assert reg_data["email"] == test_email.lower()
    assert reg_data["role"] == "owner"

    token = reg_data["access_token"]

    # 2. Login with registered user
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": test_email, "password": "Password123!"}
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["tenant_id"] == tenant_id

    # 3. Access current user profile with token
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == test_email.lower()


def test_unauthenticated_requests_rejected(client: TestClient):
    """Protected endpoints must reject requests with no token with HTTP 401."""
    resp = client.get("/api/v1/tenants/current")
    assert resp.status_code == 401


def test_tenant_isolation_boundary(client: TestClient):
    """
    Test that Tenant A and Tenant B are strictly isolated:
    - Attempting to pass Tenant B's ID in X-Tenant-ID with Tenant A's token returns 403.
    - Tenant A's updates only alter Tenant A's records.
    """
    # Create Tenant A
    email_a = f"tenant_a_{uuid.uuid4().hex[:6]}@example.com"
    resp_a = client.post("/api/v1/auth/register", json={
        "business_name": "Store Alpha",
        "email": email_a,
        "password": "Password123!",
        "plan_tier": "starter"
    })
    token_a = resp_a.json()["access_token"]
    tenant_a_id = resp_a.json()["tenant_id"]

    # Create Tenant B
    email_b = f"tenant_b_{uuid.uuid4().hex[:6]}@example.com"
    resp_b = client.post("/api/v1/auth/register", json={
        "business_name": "Store Beta",
        "email": email_b,
        "password": "Password123!",
        "plan_tier": "growth"
    })
    token_b = resp_b.json()["access_token"]
    tenant_b_id = resp_b.json()["tenant_id"]

    assert tenant_a_id != tenant_b_id

    # 1. Tenant A accesses their own employee
    emp_a_resp = client.get(
        "/api/v1/ai-employee",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert emp_a_resp.status_code == 200
    assert emp_a_resp.json()["tenant_id"] == tenant_a_id
    assert "Store Alpha" in emp_a_resp.json()["name"]

    # 2. Tenant A tries to impersonate Tenant B using X-Tenant-ID header -> 403 Forbidden
    spoof_resp = client.get(
        "/api/v1/ai-employee",
        headers={
            "Authorization": f"Bearer {token_a}",
            "X-Tenant-ID": tenant_b_id
        }
    )
    assert spoof_resp.status_code == 403
    assert "Cross-tenant violation" in spoof_resp.json()["detail"] or "Tenant mismatch" in spoof_resp.json()["detail"]

    # 3. Tenant A updates their employee name
    update_resp = client.put(
        "/api/v1/ai-employee",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Alpha Bot Custom", "tone_balance": 0.9}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["name"] == "Alpha Bot Custom"
    assert update_resp.json()["tone_balance"] == 0.9

    # 4. Verify Tenant B's employee was UNTOUCHED
    emp_b_resp = client.get(
        "/api/v1/ai-employee",
        headers={"Authorization": f"Bearer {token_b}"}
    )
    assert emp_b_resp.status_code == 200
    assert emp_b_resp.json()["name"] != "Alpha Bot Custom"
    assert "Store Beta" in emp_b_resp.json()["name"]


def test_user_settings_profile_plan_and_password_update(client: TestClient):
    """Test Settings endpoints: updating full_name, business_name, plan_tier, and password."""
    email = f"settings_{uuid.uuid4().hex[:6]}@example.com"
    reg_resp = client.post("/api/v1/auth/register", json={
        "business_name": "Initial Biz",
        "email": email,
        "full_name": "Alex Initial",
        "password": "Password123!",
        "plan_tier": "starter"
    })
    assert reg_resp.status_code == 201
    token = reg_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Update User Full Name
    profile_resp = client.put("/api/v1/auth/me", headers=headers, json={"full_name": "Alex Updated"})
    assert profile_resp.status_code == 200
    assert profile_resp.json()["full_name"] == "Alex Updated"

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Alex Updated"

    # 2. Switch Plan Tier and Update Business Name
    tenant_resp = client.put(
        "/api/v1/tenants/current",
        headers=headers,
        json={"business_name": "Scaled Commerce", "plan_tier": "growth"}
    )
    assert tenant_resp.status_code == 200
    assert tenant_resp.json()["business_name"] == "Scaled Commerce"
    assert tenant_resp.json()["plan_tier"] == "growth"

    # 3. Verify invalid current password is rejected
    bad_pw_resp = client.put(
        "/api/v1/auth/password",
        headers=headers,
        json={"current_password": "WrongPassword!", "new_password": "NewPassword456!"}
    )
    assert bad_pw_resp.status_code == 400

    # 4. Change password and verify login works with new password
    pw_resp = client.put(
        "/api/v1/auth/password",
        headers=headers,
        json={"current_password": "Password123!", "new_password": "NewPassword456!"}
    )
    assert pw_resp.status_code == 200

    login_resp = client.post("/api/v1/auth/login", json={"email": email, "password": "NewPassword456!"})
    assert login_resp.status_code == 200
    assert login_resp.json()["full_name"] == "Alex Updated"


def test_public_widget_cors_vs_strict_dashboard_cors(client: TestClient):
    """Verify third-party customer origins can embed widget chat while dashboard routes stay strict."""
    # Third-party merchant storefront preflight + GET on public widget config -> allowed
    preflight_pub = client.options(
        "/api/v1/chat/config",
        headers={
            "Origin": "https://merchant-store.example",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-Tenant-ID",
        },
    )
    assert preflight_pub.status_code == 200
    assert preflight_pub.headers.get("access-control-allow-origin") == "*"

    get_pub = client.get(
        "/api/v1/chat/config?tenant_id=ten_unknown_demo",
        headers={"Origin": "https://merchant-store.example"},
    )
    assert get_pub.status_code == 200
    assert get_pub.headers.get("access-control-allow-origin") == "*"

    # Arbitrary third-party preflight on private dashboard route -> disallowed
    preflight_priv = client.options(
        "/api/v1/tenants/current",
        headers={
            "Origin": "https://merchant-store.example",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )
    assert preflight_priv.status_code == 400
    assert preflight_priv.headers.get("access-control-allow-origin") is None
