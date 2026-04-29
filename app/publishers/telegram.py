# =============================================================================
# publishers/telegram.py — Publisher para Telegram
#
# Usa a Bot API oficial do Telegram (gratuita, sem risco de ban).
# Suporta envio com imagem (send_photo) e sem imagem (send_message).
# Mensagens formatadas em MarkdownV2.
#
# Para criar um bot:
#   1. Acesse @BotFather no Telegram
#   2. /newbot → siga as instruções
#   3. Copie o token e adicione no .env ou no dashboard do cliente
#
# Para obter o ID de um grupo/canal:
#   1. Adicione @userinfobot ao grupo
#   2. O bot responderá com o ID (número negativo para grupos)
# =============================================================================

import re
from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError
from app.publishers.base import BasePublisher


def escape_md(text: str) -> str:
    """
    Escapa caracteres especiais do MarkdownV2 do Telegram.
    Necessário para evitar erros de parsing na mensagem.
    """
    special = r"\_*[]()~`>#+-=|{}.!"
    return re.sub(f"([{re.escape(special)}])", r"\\\1", str(text))


class TelegramPublisher(BasePublisher):

    def _build_message(self, promo: dict) -> str:
        """
        Monta a mensagem formatada em MarkdownV2.

        Exemplo de output:
        🔥 *Samsung Galaxy S24 256GB*

        ~~R$ 3.499,00~~ → *R$ 2.199,00*  (37% OFF)

        👉 Ver oferta
        """
        title    = escape_md(promo.get("title", "Promoção"))
        sale     = self.format_price(float(promo.get("sale_price", 0)))
        original = promo.get("original_price")
        discount = promo.get("discount_pct")
        url      = promo.get("url", "")

        sale_str = escape_md(sale)

        lines = [f"🔥 *{title}*", ""]

        if original and float(original) > 0:
            original_str = escape_md(self.format_price(float(original)))
            discount_str = escape_md(f"{discount:.0f}%") if discount else ""
            lines.append(f"~{original_str}~ → *{sale_str}*  \\({discount_str} OFF\\)")
        else:
            lines.append(f"*{sale_str}*")

        lines += ["", f"[👉 Ver oferta]({url})"]

        return "\n".join(lines)

    async def send(self, channel_id: str, token: str, promo: dict) -> str:
        """Publica a promoção no canal Telegram especificado."""
        bot  = Bot(token=token)
        text = self._build_message(promo)
        image_url = promo.get("image_url")

        try:
            if image_url:
                await bot.send_photo(
                    chat_id=channel_id,
                    photo=image_url,
                    caption=text,
                    parse_mode=ParseMode.MARKDOWN_V2,
                )
            else:
                await bot.send_message(
                    chat_id=channel_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN_V2,
                    disable_web_page_preview=False,
                )
            return "sent"

        except TelegramError as e:
            print(f"[Telegram] Erro ao publicar em {channel_id}: {e}")
            return "failed"
