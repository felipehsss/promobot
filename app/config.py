# =============================================================================
# config.py — Configuração central do projeto
# Todas as variáveis de ambiente são lidas aqui.
# NUNCA use os.environ diretamente em outros arquivos — sempre importe `settings`.
# =============================================================================

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Banco de dados ---
    database_url: str

    # --- Redis (fila de mensagens) ---
    redis_url: str = "redis://redis:6379/0"

    # --- Webhook (fontes próprias) ---
    webhook_secret: str = "troque-esta-chave"

    # --- Amazon PA-API ---
    amazon_access_key: str = ""
    amazon_secret_key: str = ""
    amazon_partner_tag: str = ""

    # --- Telegram ---
    telegram_bot_token: str = ""  # bot padrão do sistema

    # --- Criptografia (tokens dos clientes no banco) ---
    # Gere com: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    fernet_key: str = ""

    # --- Ambiente ---
    environment: str = "development"  # development | production

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
