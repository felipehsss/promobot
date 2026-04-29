# =============================================================================
# engine/queue.py — Wrapper da fila de promoções no Redis
#
# A fila usa uma lista Redis chamada "promotions:queue".
# Coletores fazem LPUSH (inserem no início).
# O publisher worker faz RPOP (consome do final — FIFO).
# =============================================================================

import json
import redis as redis_lib
from app.config import settings

rdb = redis_lib.from_url(settings.redis_url, decode_responses=True)

QUEUE_KEY = "promotions:queue"


def enqueue(promo: dict):
    """Adiciona uma promoção na fila para ser processada pelo publisher."""
    rdb.lpush(QUEUE_KEY, json.dumps(promo, ensure_ascii=False))


def dequeue() -> dict | None:
    """
    Remove e retorna a próxima promoção da fila.
    Retorna None se a fila estiver vazia.
    """
    raw = rdb.rpop(QUEUE_KEY)
    if raw is None:
        return None
    return json.loads(raw)


def queue_size() -> int:
    """Retorna o número de promoções aguardando na fila."""
    return rdb.llen(QUEUE_KEY)


def is_channel_in_cooldown(channel_id: str) -> bool:
    """
    Verifica se um canal está em cooldown (anti-spam).
    O cooldown é definido em telegram_publisher.py ao publicar.
    """
    return rdb.exists(f"rate:{channel_id}") == 1


def set_channel_cooldown(channel_id: str, seconds: int = 120):
    """Define cooldown anti-spam para um canal."""
    rdb.setex(f"rate:{channel_id}", seconds, "1")
