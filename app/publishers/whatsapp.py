# =============================================================================
# publishers/whatsapp.py — Publisher para WhatsApp (Fase 3 — placeholder)
#
# Usará a WhatsApp Cloud API oficial da Meta.
#
# Pré-requisitos (Fase 3):
#   1. Criar conta no Meta for Developers: https://developers.facebook.com
#   2. Criar um app do tipo "Business"
#   3. Ativar o produto "WhatsApp"
#   4. Obter Phone Number ID e Access Token permanente
#   5. Aprovação do número pela Meta (pode levar dias)
#
# Custo:
#   - Gratuito para conversas iniciadas pelo usuário (janela 24h)
#   - Cobrado por conversa para mensagens de marketing
#   - Verifique tabela de preços por país em: https://developers.facebook.com/docs/whatsapp/pricing
#
# ⚠️  NÃO use soluções não-oficiais (Baileys, WPPConnect) para o SaaS.
# O número pode ser banido pela Meta, afetando todos os clientes da plataforma.
# =============================================================================

from app.publishers.base import BasePublisher


class WhatsAppPublisher(BasePublisher):

    async def send(self, channel_id: str, token: str, promo: dict) -> str:
        """
        TODO (Fase 3): Implementar via WhatsApp Cloud API.

        Endpoint:
            POST https://graph.facebook.com/v19.0/{phone_number_id}/messages
            Authorization: Bearer {token}

        Payload para mensagem de texto:
        {
            "messaging_product": "whatsapp",
            "to": "{numero}",
            "type": "text",
            "text": {"body": "mensagem aqui"}
        }
        """
        print("[WhatsApp] Publisher ainda não implementado (Fase 3).")
        return "failed"
