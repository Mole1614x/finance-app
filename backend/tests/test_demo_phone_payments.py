from backend.tests.test_auth import client
from backend.tests.test_ledger import headers, login, init, balances, assert_reconciled
from backend.tests.test_payments import send, receive
from backend.app.auth import engine
from backend.app.ledger import STARTING_MINOR
from backend.app.seed_demo_recipients import seed
from sqlalchemy.orm import Session
from mobile.payment_data import parse_recipient
import pytest

AUTH = "/api/v1/auth"
PAY = "/api/v1/payments"

def claim(c, h, phone):
    return c.post(AUTH+"/demo-phone", headers=h, json={"phone": phone})

def resolve(c, h, phone):
    return c.post(PAY+"/resolve-phone", headers=h, json={"phone": phone})

def test_phone_transfer_and_recent_contacts(client):
    a, b = headers(client), login(client)
    assert claim(client, b, "9000000003").status_code == 200
    assert claim(client, a, "+91 9000000003").status_code == 409
    assert claim(client, b, "9000000004").status_code == 409
    assert claim(client, a, "9876543210").status_code == 400
    assert resolve(client, b, "9000000003").status_code == 400
    assert resolve(client, a, "9000000003").status_code == 404
    assert resolve(client, {}, "9000000003").status_code == 401
    init(client, a)
    init(client, b)
    client.patch(AUTH+"/me", headers=b, json={"display_name": "Receiver"})
    result = resolve(client, a, "+91 9000000003")
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["display_name"] == "Receiver"
    assert data["payment_id"] == receive(client,b)["payment_id"]
    paid = send(client, a, data["payment_id"])
    assert paid.status_code == 200, paid.text
    assert send(client, a, data["payment_id"]).json() == paid.json()
    assert balances(client,a)["checking"] == STARTING_MINOR-50000
    assert balances(client,b)["checking"] == STARTING_MINOR+50000
    assert client.get(PAY+"/recent-contacts", headers=a).json()["contacts"] == [
        {"phone":"9000000003","display_name":"Receiver"}]
    assert client.get(PAY+"/recent-contacts", headers=b).json()["contacts"] == []
    history = client.get("/api/v1/transactions", headers=a, params={"kind":"sent"}).json()
    assert history["items"][0]["counterparty_name"] == "Receiver"
    assert_reconciled()

def test_signup_and_builtin_receivers(client):
    a = headers(client)
    init(client,a)
    assert claim(client,a,"9000000001").status_code == 409
    r = client.post(AUTH+"/register", json={"email":"new@example.com","password":"demo-password","demo_phone":"9000000004"})
    assert r.status_code == 201, r.text
    assert claim(client,a,"9000000004").status_code == 409
    with Session(engine()) as db:
        seed(db)
    first = resolve(client,a,"9000000001").json()
    assert first["display_name"] == "Demo Receiver One"
    assert send(client,a,first["payment_id"]).status_code == 200
    with Session(engine()) as db:
        seed(db)
    assert resolve(client,a,"9000000001").json() == first
    assert balances(client,a)["checking"] == STARTING_MINOR-50000
    assert_reconciled()

def test_mobile_recipient_parser():
    assert parse_recipient("+91 9000000001") == ("phone","9000000001")
    assert parse_recipient("arth-demo:00000000-0000-0000-0000-000000000000")[0] == "id"
    for value in ("upi://pay", "9876543210", "900000001"):
        with pytest.raises(ValueError):
            parse_recipient(value)
