# =============================================================================
# api/dashboard.py — Rotas do painel de controle SaaS (Fase 2)
#
# Endpoints disponíveis:
#   GET  /dashboard/clients          → lista todos os clientes
#   POST /dashboard/clients          → cria um novo cliente
#   GET  /dashboard/clients/{id}     → detalhes de um cliente
#   POST /dashboard/clients/{id}/channels  → adiciona canal ao cliente
#   POST /dashboard/clients/{id}/rules     → adiciona regra ao cliente
#   GET  /dashboard/stats            → estatísticas gerais do sistema
#   POST /dashboard/usage/reset      → reseta contadores mensais (cron)
#
# TODO Fase 2: Adicionar autenticação JWT para proteger estas rotas.
# Por ora, são abertas para facilitar desenvolvimento e testes.
# =============================================================================

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.session import get_db
from app.db.models import Client, ClientChannel, Rule, PublishLog
from app.engine.queue import queue_size

router = APIRouter()


# --- Schemas Pydantic ---

class ClientCreate(BaseModel):
    name:          str
    email:         str
    plan:          str = "starter"   # starter | pro | business
    monthly_limit: int = 200


class ChannelCreate(BaseModel):
    platform:   str    # "telegram" | "whatsapp"
    channel_id: str    # ID do grupo/canal
    bot_token:  str    # token do bot


class RuleCreate(BaseModel):
    name:       str
    rules_json: str  # JSON com lista de regras
    logic:      str = "AND"


# --- Endpoints de Clientes ---

@router.get("/clients")
def list_clients(db: Session = Depends(get_db)):
    """Lista todos os clientes com seu uso atual."""
    clients = db.query(Client).filter_by(active=True).all()
    return [
        {
            "id":            str(c.id),
            "name":          c.name,
            "email":         c.email,
            "plan":          c.plan,
            "monthly_limit": c.monthly_limit,
            "usage_count":   c.usage_count,
            "usage_pct":     round(c.usage_count / c.monthly_limit * 100, 1),
            "created_at":    c.created_at.isoformat(),
        }
        for c in clients
    ]


@router.post("/clients", status_code=201)
def create_client(data: ClientCreate, db: Session = Depends(get_db)):
    """Cria um novo cliente no SaaS."""
    existing = db.query(Client).filter_by(email=data.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email já cadastrado.")

    client = Client(
        name=data.name,
        email=data.email,
        plan=data.plan,
        monthly_limit=data.monthly_limit,
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return {"id": str(client.id), "name": client.name, "plan": client.plan}


@router.get("/clients/{client_id}")
def get_client(client_id: str, db: Session = Depends(get_db)):
    """Retorna detalhes completos de um cliente."""
    client = db.query(Client).filter_by(id=client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")

    return {
        "id":            str(client.id),
        "name":          client.name,
        "email":         client.email,
        "plan":          client.plan,
        "monthly_limit": client.monthly_limit,
        "usage_count":   client.usage_count,
        "channels":      [{"id": str(ch.id), "platform": ch.platform, "channel_id": ch.channel_id} for ch in client.channels],
        "rules":         [{"id": str(r.id), "name": r.name, "logic": r.logic} for r in client.rules],
    }


# --- Endpoints de Canais ---

@router.post("/clients/{client_id}/channels", status_code=201)
def add_channel(client_id: str, data: ChannelCreate, db: Session = Depends(get_db)):
    """Adiciona um canal de publicação para um cliente."""
    client = db.query(Client).filter_by(id=client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")

    # Criptografa o token antes de salvar
    token_to_store = data.bot_token
    try:
        from cryptography.fernet import Fernet
        from app.config import settings
        if settings.fernet_key:
            f = Fernet(settings.fernet_key.encode())
            token_to_store = f.encrypt(data.bot_token.encode()).decode()
    except Exception:
        pass  # salva sem criptografia se a chave não estiver configurada

    channel = ClientChannel(
        client_id=client_id,
        platform=data.platform,
        channel_id=data.channel_id,
        bot_token=token_to_store,
    )
    db.add(channel)
    db.commit()
    db.refresh(channel)
    return {"id": str(channel.id), "platform": channel.platform}


# --- Endpoints de Regras ---

@router.post("/clients/{client_id}/rules", status_code=201)
def add_rule(client_id: str, data: RuleCreate, db: Session = Depends(get_db)):
    """Adiciona um conjunto de regras para um cliente."""
    # Valida o JSON das regras
    try:
        parsed = json.loads(data.rules_json)
        assert isinstance(parsed, list)
    except Exception:
        raise HTTPException(status_code=400, detail="rules_json deve ser um array JSON válido.")

    rule = Rule(
        client_id=client_id,
        name=data.name,
        rules_json=data.rules_json,
        logic=data.logic,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"id": str(rule.id), "name": rule.name}


# --- Estatísticas ---

@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Retorna estatísticas gerais do sistema."""
    total_clients    = db.query(Client).filter_by(active=True).count()
    total_published  = db.query(PublishLog).filter_by(status="sent").count()
    total_failed     = db.query(PublishLog).filter_by(status="failed").count()
    total_channels   = db.query(ClientChannel).filter_by(active=True).count()

    return {
        "total_clients":   total_clients,
        "total_channels":  total_channels,
        "total_published": total_published,
        "total_failed":    total_failed,
        "queue_size":      queue_size(),
    }


# --- Reset mensal de uso (chamar via cron todo dia 1) ---

@router.post("/usage/reset")
def reset_monthly_usage(db: Session = Depends(get_db)):
    """
    Reseta o contador de uso de todos os clientes.
    Deve ser chamado via cron job no primeiro dia de cada mês.
    Exemplo de cron: 0 0 1 * * curl -X POST http://localhost:8000/dashboard/usage/reset
    """
    updated = db.query(Client).update({"usage_count": 0})
    db.commit()
    return {"message": f"{updated} clientes tiveram o uso resetado."}
