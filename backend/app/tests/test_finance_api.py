from io import BytesIO
from app.tests.conftest import register_and_verify_user


def _auth_header(token: str):
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_requests_blocked(client):
    assert client.get("/api/v1/expenses").status_code == 401
    assert client.get("/api/v1/incomes").status_code == 401
    assert client.get("/api/v1/budgets").status_code == 401
    assert client.get("/api/v1/transactions").status_code == 401
    assert client.get("/api/v1/analytics/summary").status_code == 401
    assert client.get("/api/v1/users/profile").status_code == 401


def test_strict_user_isolation_and_crud(client, sent_emails):
    u1 = register_and_verify_user(client, sent_emails, full_name="User One", email="u1@example.com")
    u2 = register_and_verify_user(client, sent_emails, full_name="User Two", email="u2@example.com")
    h1 = _auth_header(u1["access"])
    h2 = _auth_header(u2["access"])

    # Create income & expense for user 1
    inc_res = client.post(
        "/api/v1/incomes",
        json={"title": "Salary", "amount": 50000, "category": "Salary", "date": "2026-09-01", "description": "Sep pay"},
        headers=h1,
    )
    assert inc_res.status_code == 201
    inc_id = inc_res.json()["id"]

    exp_res = client.post(
        "/api/v1/expenses",
        json={"title": "Groceries", "amount": 4500.5, "category": "groceries", "date": "2026-09-05"},
        headers=h1,
    )
    assert exp_res.status_code == 201
    exp_id = exp_res.json()["id"]

    # Budget upsert
    b1 = client.post("/api/v1/budgets", json={"category": "groceries", "amount": 6000, "month": "2026-09"}, headers=h1)
    assert b1.status_code == 201
    b2 = client.post("/api/v1/budgets", json={"category": "groceries", "amount": 8000, "month": "2026-09"}, headers=h1)
    assert b2.status_code == 200
    assert b2.json()["id"] == b1.json()["id"]
    assert b2.json()["amount"] == 8000.0

    # User 2 cannot read, update, or delete User 1's records
    assert client.get("/api/v1/incomes", headers=h2).json() == []
    assert client.get(f"/api/v1/incomes/{inc_id}", headers=h2).status_code == 404
    assert client.patch(f"/api/v1/expenses/{exp_id}", json={"amount": 1}, headers=h2).status_code == 404
    assert client.delete(f"/api/v1/expenses/{exp_id}", headers=h2).status_code == 404
    assert client.delete(f"/api/v1/budgets/{b1.json()['id']}", headers=h2).status_code == 404
    assert client.get("/api/v1/transactions", headers=h2).json()["count"] == 0

    # User 1 analytics accurate
    an = client.get("/api/v1/analytics/summary?month=2026-09", headers=h1)
    assert an.status_code == 200
    summary = an.json()["summary"]
    assert summary["total_income"] == 50000.0
    assert summary["total_expense"] == 4500.5
    assert summary["total_balance"] == 45499.5
    assert len(an.json()["budget_overview"]["categories"]) == 1


def test_transactions_filtering_pagination_and_csv(client, sent_emails):
    u1 = register_and_verify_user(client, sent_emails, email="txn@example.com")
    h1 = _auth_header(u1["access"])

    for i in range(1, 6):
        client.post(
            "/api/v1/incomes",
            json={"title": f"Income {i}", "amount": 1000 * i, "category": "Salary", "date": f"2026-09-0{i}"},
            headers=h1,
        )
        client.post(
            "/api/v1/expenses",
            json={"title": f"Expense {i}", "amount": 500 * i, "category": "groceries" if i % 2 == 0 else "dining", "date": f"2026-09-1{i}"},
            headers=h1,
        )

    res = client.get("/api/v1/transactions?page=1&page_size=4", headers=h1)
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == 10
    assert body["total_pages"] == 3
    assert len(body["results"]) == 4
    assert body["summary"]["filtered_income"] == 15000.0
    assert body["summary"]["filtered_expense"] == 7500.0

    # Search, category, min/max amount, sort
    assert client.get("/api/v1/transactions?search=Income 3", headers=h1).json()["count"] == 1
    assert client.get("/api/v1/transactions?category=groceries", headers=h1).json()["count"] == 2
    assert client.get("/api/v1/transactions?sort_by=amount-desc", headers=h1).json()["results"][0]["amount"] == 5000.0
    rng = client.get("/api/v1/transactions?min_amount=2000&max_amount=4000", headers=h1).json()["results"]
    assert all(2000 <= item["amount"] <= 4000 for item in rng)

    # CSV export
    csv_res = client.get("/api/v1/transactions?export=csv", headers=h1)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "INCOME,Income 1" in csv_res.text


def test_receipt_upload_security_and_cleanup(client, sent_emails, temp_media_root):
    u1 = register_and_verify_user(client, sent_emails, email="rec1@example.com")
    u2 = register_and_verify_user(client, sent_emails, email="rec2@example.com")
    h1 = _auth_header(u1["access"])
    h2 = _auth_header(u2["access"])

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
    res = client.post(
        "/api/v1/expenses",
        data={"title": "Office", "amount": "1250", "category": "groceries", "date": "2026-09-10"},
        files={"receipt": ("invoice.png", BytesIO(png_bytes), "image/png")},
        headers=h1,
    )
    assert res.status_code == 201
    receipt_url = res.json()["receipt"]
    exp_id = res.json()["id"]
    assert receipt_url and "/api/v1/receipts/file/" in receipt_url

    # Owner can view receipt using signed URL (no Authorization header needed for <img>/<iframe>)
    path_and_query = receipt_url.split("testserver")[-1]
    assert client.get(path_and_query).status_code == 200

    # Without token or Bearer header -> 401
    path_only = path_and_query.split("?")[0]
    assert client.get(path_only).status_code == 401

    # Other user with their own Bearer JWT cannot access User 1's receipt -> 404
    assert client.get(path_only, headers=h2).status_code == 404

    # Spoofed extension / invalid content rejected
    bad_ext = client.post(
        "/api/v1/expenses",
        data={"title": "Bad", "amount": "10", "category": "other", "date": "2026-09-10"},
        files={"receipt": ("evil.exe", BytesIO(b"MZ1234"), "application/octet-stream")},
        headers=h1,
    )
    assert bad_ext.status_code == 400

    spoofed = client.post(
        "/api/v1/expenses",
        data={"title": "Spoof", "amount": "10", "category": "other", "date": "2026-09-10"},
        files={"receipt": ("fake.png", BytesIO(b"not a real png"), "image/png")},
        headers=h1,
    )
    assert spoofed.status_code == 400

    # Clear receipt removes it from DB and disk
    clear_res = client.patch(
        f"/api/v1/expenses/{exp_id}",
        data={"clear_receipt": "true"},
        headers=h1,
    )
    assert clear_res.status_code == 200
    assert clear_res.json()["receipt"] is None
    assert client.get(path_only, headers=h1).status_code == 404


def test_profile_email_change_requires_reverification(client, sent_emails):
    u1 = register_and_verify_user(client, sent_emails, email="p1@example.com")
    register_and_verify_user(client, sent_emails, email="taken@example.com")
    h1 = _auth_header(u1["access"])

    # Cannot update to another user's email
    assert client.put("/api/v1/users/profile", json={"email": "taken@example.com"}, headers=h1).status_code == 409

    # Updating to new email resets verification and sends fresh email
    upd = client.put(
        "/api/v1/users/profile",
        json={"full_name": "Updated Name", "email": "newp1@example.com", "currency": "USD", "currency_symbol": "$"},
        headers=h1,
    )
    assert upd.status_code == 200
    assert upd.json()["is_verified"] is False
    assert upd.json()["email"] == "newp1@example.com"
    assert upd.json()["currency"] == "USD"
    assert sent_emails[-1]["to"] == "newp1@example.com"
