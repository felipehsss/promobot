# =============================================================================
# api/main.py — Entry point da API FastAPI
#
# Rotas disponíveis:
#   GET  /health              → status do sistema
#   POST /webhook/promotion   → recebe promoções externas
#   GET  /dashboard/clients   → lista clientes (Fase 2)
#   POST /dashboard/clients   → cria cliente (Fase 2)
#   GET  /dashboard/stats     → estatísticas gerais (Fase 2)
# =============================================================================

from fastapi import FastAPI
from app.api.webhook import router as webhook_router
from app.api.dashboard import router as dashboard_router
from app.db.session import init_db

app = FastAPI(
    title="PromoBot API",
    description="Bot de promoções automático — MVP + SaaS",
    version="1.0.0",
)

app.include_router(webhook_router, tags=["Webhook"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])


@app.on_event("startup")
async def startup():
    init_db()
    print("[API] Banco de dados inicializado.")


@app.get("/health")
async def health():
    """Endpoint de health check — usado pelo Docker e monitoramento."""
    from app.engine.queue import queue_size
    return {
        "status":     "ok",
        "queue_size": queue_size(),
    }
