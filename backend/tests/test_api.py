from app.signals import find_red_flags

SCAM = "URGENT! You have won a $1000 gift card. Claim now at bit.ly/claim-prize before it expires today"
SAFE = "Hey, are we still on for dinner at 7 tonight? I'll bring dessert."


def test_scam_message_is_flagged(client):
    r = client.post("/api/check", json={"text": SCAM})
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] == "likely_scam"
    assert body["probability"] > 0.7
    codes = {f["code"] for f in body["red_flags"]}
    assert {"urgency", "prize", "short_link"} <= codes


def test_normal_message_is_safe(client):
    body = client.post("/api/check", json={"text": SAFE}).json()
    assert body["verdict"] == "likely_safe"
    assert body["red_flags"] == []


def test_empty_message_rejected(client):
    assert client.post("/api/check", json={"text": ""}).status_code == 422
    assert client.post("/api/check", json={"text": "   "}).status_code == 422


def test_feedback_and_stats(client):
    check_id = client.post("/api/check", json={"text": SCAM}).json()["id"]
    assert client.post(f"/api/checks/{check_id}/feedback", json={"is_scam": True}).status_code == 204
    assert client.post("/api/checks/999/feedback", json={"is_scam": True}).status_code == 404

    stats = client.get("/api/stats").json()
    assert stats["total_checks"] == 1
    assert stats["feedback_count"] == 1
    assert stats["feedback_agreement"] == 1.0
    assert stats["model_metrics"]["f1"] > 0.85

    recent = client.get("/api/checks").json()
    assert recent[0]["user_label"] == 1


def test_red_flags_credentials_and_payment():
    codes = {f.code for f in find_red_flags("Send me the verification code and buy iTunes gift cards")}
    assert {"credentials", "payment_method"} <= codes
