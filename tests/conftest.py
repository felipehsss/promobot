# =============================================================================
# tests/conftest.py — Configuração global dos testes
# =============================================================================

import os
import pytest

# Define variáveis de ambiente mínimas para os testes rodarem sem .env real
os.environ.setdefault("DATABASE_URL",    "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL",       "redis://localhost:6379/0")
os.environ.setdefault("WEBHOOK_SECRET",  "troque-esta-chave")
os.environ.setdefault("FERNET_KEY",      "")
