# =============================================================================
# tests/test_webhook.py — Testes do endpoint de webhook
#
# Execute com: pytest tests/test_webhook.py -v
# Requer: pip install httpx pytest pytest-asyncio
# =============================================================================

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Mock das dependências externas antes de importar o app
with patch("app.db.session.init_db"), \
     patch("app.engine.queue.enqueue"):
    from app.api.main import app

client = TestClient(app)

VALID_SECRET = "troque-esta-chave"
VALID_PROMO  = {
    "title":          "Notebook Dell 16GB RAM",
    "url":            "https://loja.com/notebook-dell",
    "sale_price":     2499.00,
    "original_price": 3999.00,
    "category":       "informatica",
}


def test_webhook_sem_secret_retorna_422():
    resp = client.post("/webhook/promotion", json=VALID_PROMO)
    assert resp.status_code == 422  # header obrigatório ausente


def test_webhook_secret_errado_retorna_401():
    resp = client.post(
        "/webhook/promotion",
        json=VALID_PROMO,
        headers={"X-Webhook-Secret": "chave-errada"},
    )
    assert resp.status_code == 401


@patch("app.api.webhook.enqueue")
def test_webhook_valido_retorna_queued(mock_enqueue):
    resp = client.post(
        "/webhook/promotion",
        json=VALID_PROMO,
        headers={"X-Webhook-Secret": VALID_SECRET},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "queued"
    assert "dedup_hash" in data
    assert len(data["dedup_hash"]) == 64  # SHA-256 hex
    mock_enqueue.assert_called_once()


@patch("app.api.webhook.enqueue")
def test_webhook_calcula_discount_pct(mock_enqueue):
    """Se discount_pct não vier, deve ser calculado automaticamente."""
    promo_sem_desconto = {**VALID_PROMO}
    del promo_sem_desconto.get  # garante que não tem discount_pct

    promo = {
        "title":          "Produto Teste",
        "url":            "https://teste.com/produto",
        "sale_price":     50.0,
        "original_price": 100.0,
        # discount_pct ausente
    }

    resp = client.post(
        "/webhook/promotion",
        json=promo,
        headers={"X-Webhook-Secret": VALID_SECRET},
    )
    assert resp.status_code == 200
    # Verifica que o enqueue foi chamado com discount_pct calculado
    called_with = mock_enqueue.call_args[0][0]
    assert called_with["discount_pct"] == 50.0


@patch("app.api.webhook.enqueue")
def test_webhook_sem_imagem_aceito(mock_enqueue):
    """image_url é opcional."""
    promo = {
        "title":      "Produto sem imagem",
        "url":        "https://loja.com/produto",
        "sale_price": 99.90,
    }
    resp = client.post(
        "/webhook/promotion",
        json=promo,
        headers={"X-Webhook-Secret": VALID_SECRET},
    )
    assert resp.status_code == 200


def test_webhook_sem_sale_price_retorna_422():
    """sale_price é obrigatório."""
    promo_invalido = {"title": "Sem preço", "url": "https://teste.com"}
    resp = client.post(
        "/webhook/promotion",
        json=promo_invalido,
        headers={"X-Webhook-Secret": VALID_SECRET},
    )
    assert resp.status_code == 422


def test_health_check():
    with patch("app.api.main.queue_size", return_value=0):
        resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
