# =============================================================================
# workers/publisher_worker.py — Worker que consome a fila e publica nos canais
#
# Fluxo por promoção:
#   1. Remove da fila Redis
#   2. Verifica deduplicação global (hash já visto?)
#   3. Para cada cliente ativo:
#       a. Verifica limite mensal do plano
#       b. Avalia regras do cliente
#       c. Verifica cooldown do canal (anti-spam)
#       d. Publica na plataforma correta
#       e. Registra no publish_log
#       f. Incrementa usage_count do cliente
# =============================================================================

import asyncio
from app.db.session import init_db, SessionLocal
from app.db.models import Client, ClientChannel, Rule, PublishLog
from app.engine.rule_engine import PromotionData, evaluate_ruleset
from app.engine.dedup import is_duplicate, mark_seen
from app.engine.queue import dequeue, queue_size, is_channel_in_cooldown, set_channel_cooldown
from app.publishers.telegram import TelegramPublisher
from app.publishers.whatsapp import WhatsAppPublisher

# Cooldown anti-spam por canal (segundos)
CHANNEL_COOLDOWN = 120  # 2 minutos entre mensagens no mesmo canal

# Mapa de plataforma → publisher
PUBLISHERS = {
    "telegram":  TelegramPublisher(),
    "whatsapp":  WhatsAppPublisher(),
}


async def process_promotion(db, promo_data: dict):
    """Processa uma promoção e publica nos canais elegíveis."""

    # 1. Deduplicação global
    dedup_hash = promo_data.get("dedup_hash", "")
    if dedup_hash and is_duplicate(dedup_hash):
        return  # Já foi processada, descarta silenciosamente

    if dedup_hash:
        mark_seen(dedup_hash)

    # 2. Converte para objeto de avaliação de regras
    promo = PromotionData(
        title=promo_data.get("title", ""),
        url=promo_data.get("url", ""),
        sale_price=float(promo_data.get("sale_price", 0)),
        original_price=float(promo_data.get("original_price", 0)),
        discount_pct=float(promo_data.get("discount_pct", 0)),
        category=promo_data.get("category", "geral"),
        image_url=promo_data.get("image_url", ""),
        source_name=promo_data.get("source_name", ""),
    )

    # 3. Itera sobre todos os canais ativos de todos os clientes
    channels = (
        db.query(ClientChannel)
        .join(Client)
        .filter(ClientChannel.active == True, Client.active == True)
        .all()
    )

    for channel in channels:
        client = channel.client

        # Verifica limite mensal do plano
        if client.usage_count >= client.monthly_limit:
            continue

        # Avalia as regras do cliente para este canal
        rules = db.query(Rule).filter_by(client_id=client.id, active=True).all()

        # Se não há regras, publica tudo
        if rules:
            passed = any(
                evaluate_ruleset(promo, r.rules_json, r.logic)
                for r in rules
            )
            if not passed:
                continue

        # Verifica cooldown anti-spam do canal
        if is_channel_in_cooldown(str(channel.id)):
            # Recoloca na fila para tentar depois
            from app.engine.queue import enqueue
            enqueue(promo_data)
            continue

        # Seleciona o publisher correto
        publisher = PUBLISHERS.get(channel.platform)
        if not publisher:
            print(f"[Publisher] Plataforma desconhecida: {channel.platform}")
            continue

        # Decripta o bot_token (Fernet)
        try:
            from cryptography.fernet import Fernet
            from app.config import settings
            if settings.fernet_key:
                f = Fernet(settings.fernet_key.encode())
                token = f.decrypt(channel.bot_token.encode()).decode()
            else:
                token = channel.bot_token  # sem criptografia em dev
        except Exception as e:
            print(f"[Publisher] Erro ao decriptar token: {e}")
            continue

        # Publica
        status = await publisher.send(channel.channel_id, token, promo_data)
        print(f"[Publisher] {channel.platform} | {promo['title'][:50]} | {status}")

        # Registra no log
        log = PublishLog(
            channel_id=channel.id,
            status=status,
            error_msg=None if status == "sent" else "Falha no envio",
        )
        db.add(log)

        if status == "sent":
            client.usage_count += 1
            set_channel_cooldown(str(channel.id), CHANNEL_COOLDOWN)

    db.commit()


async def run():
    """Loop principal do publisher worker."""
    init_db()
    db = SessionLocal()
    print("[PublisherWorker] Iniciado. Aguardando promoções na fila...")

    try:
        while True:
            promo_data = dequeue()

            if promo_data is None:
                # Fila vazia — aguarda antes de checar novamente
                await asyncio.sleep(3)
                continue

            try:
                await process_promotion(db, promo_data)
            except Exception as e:
                print(f"[PublisherWorker] Erro ao processar promoção: {e}")

            await asyncio.sleep(0.5)

    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(run())
