from fastapi.testclient import TestClient

from main import app


def test_liveness():
    with TestClient(app) as client:
        response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_missing_telegram_configuration(monkeypatch):
    import main
    monkeypatch.setattr(main.settings, "telegram_bot_token", None)
    monkeypatch.setattr(main.settings, "telegram_webhook_secret", None)
    monkeypatch.setattr(main.settings, "database_url", "")
    with TestClient(app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["telegram_bot_configured"] is False
    assert body["telegram_webhook_configured"] is False


def test_webhook_rejects_missing_secret(monkeypatch):
    import app.modules.telegram.webhook as webhook
    monkeypatch.setattr(webhook, "get_settings", lambda: type("Settings", (), {"telegram_webhook_secret": None})())
    with TestClient(app) as client:
        response = client.post("/api/v1/telegram/webhook", json={"update_id": 1})
    assert response.status_code == 503
