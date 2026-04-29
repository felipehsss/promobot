# =============================================================================
# api/webhook.py — Endpoint para receber promoções de fontes próprias
#
# Uso:
#   POST /webhook/promotion
#   Headers: X-Webhook-Secret: <sua_chave>
#   Body: JSON com dados da promoção
#
# Qualquer parceiro ou fonte exclusiva envia para este endpoint.
# A promoção é validada, normalizada e enfileirada automaticamente.
# =============================================================================

import hashlib
from fastapi import APIRouter, Header, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
from app.config import settings
from app.engine.queue import enqueue

router = APIRouter()


class IncomingPromotion(BaseModel):
    """Schema de uma promoção recebida via webhook."""
    title:          str
    url:            str                    # URL do produto
    image_url:      Optional[str] = None
    original_price: Optional[float] = None
    sale_price:     float                  # obrigatório
    discount_pct:   Optional[float] = None
    category:       Optional[str] = "geral"
    expires_at:     Optional[datetime] = None
    source_name:    Optional[str] = "webhook"


def verify_secret(x_webhook_secret: str = Header(...)):
    """Valida a chave secreta do webhook."""
    if x_webhook_secret != settings.webhook_secret:
        raise HTTPException(status_code=401, detail="Webhook secret inválido.")


@router.post("/webhook/promotion", dependencies=[Depends(verify_secret)])
async def receive_promotion(promo: IncomingPromotion):
    """
    Recebe uma promoção de uma fonte externa.
    Calcula campos faltantes e enfileira para processamento.
    """
    data = promo.dict()

    # Calcula discount_pct se não veio mas temos os dois preços
    if data["discount_pct"] is None and data["original_price"]:
        data["discount_pct"] = round(
            (1 - data["sale_price"] / data["original_price"]) * 100, 1
        )

    # Serializa expires_at para string (JSON não suporta datetime nativo)
    if data.get("expires_at"):
        data["expires_at"] = data["expires_at"].isoformat()

    # Gera hash de deduplicação
    raw = f"{data['title'].lower().strip()}{data['url'].lower().strip()}"
    data["dedup_hash"] = hashlib.sha256(raw.encode()).hexdigest()

    enqueue(data)

    return {
        "status":      "queued",
        "dedup_hash":  data["dedup_hash"],
        "title":       data["title"][:80],
    }
