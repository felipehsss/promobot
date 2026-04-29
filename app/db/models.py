# =============================================================================
# db/models.py — Modelos do banco de dados (SQLAlchemy)
#
# Tabelas:
#   clients         → clientes do SaaS (você mesmo no MVP)
#   sources         → fontes de promoções (Pelando, Amazon, Webhook, etc.)
#   promotions      → promoções coletadas e normalizadas
#   rules           → regras de filtragem por cliente
#   client_channels → canais de publicação por cliente (Telegram, WhatsApp)
#   publish_log     → histórico de publicações (base da cobrança por volume)
# =============================================================================

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, Integer, Float,
    Numeric, ForeignKey, DateTime, Text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Client(Base):
    """
    Representa um cliente do SaaS.
    No MVP, você cria um único registro para si mesmo.
    No SaaS, cada assinante terá seu registro aqui.
    """
    __tablename__ = "clients"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name          = Column(String(200), nullable=False)
    email         = Column(String(200), unique=True, nullable=False)

    # Plano atual: starter (200/mês) | pro (1000/mês) | business (ilimitado)
    plan          = Column(String(50), default="starter")
    monthly_limit = Column(Integer, default=200)
    usage_count   = Column(Integer, default=0)  # resetado todo mês

    active        = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

    # Relacionamentos
    rules    = relationship("Rule",          back_populates="client", cascade="all, delete-orphan")
    channels = relationship("ClientChannel", back_populates="client", cascade="all, delete-orphan")


class Source(Base):
    """
    Representa uma fonte de promoções.
    Cada fonte tem um tipo e uma configuração em JSON.

    Exemplos de config_json:
      RSS:     {"url": "https://pelando.com.br/api/rss/deals"}
      API:     {"access_key": "...", "partner_tag": "..."}
      Webhook: {"secret": "..."}
    """
    __tablename__ = "sources"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name            = Column(String(100), nullable=False)  # "pelando", "amazon", "webhook"
    type            = Column(String(50),  nullable=False)  # "rss" | "api" | "webhook" | "scraper"
    config_json     = Column(Text)
    active          = Column(Boolean, default=True)
    last_fetched_at = Column(DateTime)

    promotions = relationship("Promotion", back_populates="source")


class Promotion(Base):
    """
    Promoção coletada e normalizada de qualquer fonte.
    O campo dedup_hash (SHA-256 de título+URL) garante que
    a mesma promoção nunca seja processada duas vezes.
    """
    __tablename__ = "promotions"

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id      = Column(UUID(as_uuid=True), ForeignKey("sources.id"), nullable=False)
    title          = Column(String(500), nullable=False)
    url            = Column(Text, nullable=False)
    image_url      = Column(Text)
    original_price = Column(Numeric(10, 2))
    sale_price     = Column(Numeric(10, 2))
    discount_pct   = Column(Float)
    category       = Column(String(100))

    # Hash SHA-256 de (título + URL) normalizado — evita duplicatas
    dedup_hash     = Column(String(64), unique=True, nullable=False)

    expires_at     = Column(DateTime)
    created_at     = Column(DateTime, default=datetime.utcnow)

    source = relationship("Source",     back_populates="promotions")
    logs   = relationship("PublishLog", back_populates="promotion")


class Rule(Base):
    """
    Conjunto de regras de filtragem de um cliente.
    As regras ficam em JSON para permitir configuração
    via dashboard sem alterar o código.

    Exemplo de rules_json:
    [
      {"field": "discount_pct", "operator": ">=", "value": 30},
      {"field": "sale_price",   "operator": "<=", "value": 500},
      {"field": "category",     "operator": "in", "value": ["eletronicos"]}
    ]
    """
    __tablename__ = "rules"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id  = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    name       = Column(String(200))
    rules_json = Column(Text, nullable=False)
    logic      = Column(String(10), default="AND")  # "AND" | "OR"
    active     = Column(Boolean, default=True)

    client = relationship("Client", back_populates="rules")


class ClientChannel(Base):
    """
    Canal de publicação de um cliente.
    Cada cliente pode ter múltiplos canais em múltiplas plataformas.
    O bot_token é armazenado criptografado via Fernet.
    """
    __tablename__ = "client_channels"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id  = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    platform   = Column(String(50), nullable=False)   # "telegram" | "whatsapp" | "discord"
    channel_id = Column(String(200), nullable=False)  # ID do grupo/canal na plataforma
    bot_token  = Column(Text)                         # SEMPRE criptografado
    active     = Column(Boolean, default=True)

    client = relationship("Client",     back_populates="channels")
    logs   = relationship("PublishLog", back_populates="channel")


class PublishLog(Base):
    """
    Registro de cada publicação realizada.
    Base da cobrança por volume — cada linha "sent" conta como 1 publicação.
    Também serve para auditoria e debugging.
    """
    __tablename__ = "publish_log"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    promotion_id = Column(UUID(as_uuid=True), ForeignKey("promotions.id"), nullable=True)
    channel_id   = Column(UUID(as_uuid=True), ForeignKey("client_channels.id"), nullable=False)
    status       = Column(String(50), default="sent")  # "sent" | "failed" | "skipped"
    error_msg    = Column(Text)                        # detalhes em caso de falha
    published_at = Column(DateTime, default=datetime.utcnow)

    promotion = relationship("Promotion",     back_populates="logs")
    channel   = relationship("ClientChannel", back_populates="logs")
