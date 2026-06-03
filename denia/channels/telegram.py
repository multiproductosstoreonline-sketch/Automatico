import os
import json
import logging
from denia.channels import Channel

logging.basicConfig(level=logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


class TelegramChannel(Channel):
    def __init__(self, token=None):
        super().__init__("telegram")
        self.token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.app = None
        self._load_token()

    def _load_token(self):
        if self.token:
            return
        config_path = os.path.expanduser("~/.config/denia/channels.json")
        if os.path.exists(config_path):
            with open(config_path) as f:
                cfg = json.load(f)
            self.token = cfg.get("telegram", {}).get("bot_token", "")

    def start(self):
        if not self.token:
            print("[Telegram] ERROR: No hay TOKEN. Crea un bot en @BotFather y configura TELEGRAM_BOT_TOKEN")
            return

        from telegram.ext import Application, MessageHandler, filters

        self.app = Application.builder().token(self.token).build()
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_update))
        print(f"[Telegram] Bot iniciado. Busca tu bot en Telegram.")
        self.app.run_polling(allowed_updates=["messages"])

    async def _handle_update(self, update, context):
        user = update.effective_user
        text = update.message.text.strip()
        if not text:
            return

        user_id = str(user.id)
        print(f"[Telegram] {user.first_name}: {text[:50]}...")

        try:
            response = self.agent.chat(text)
            await update.message.reply_text(response[:4000])
        except Exception as e:
            await update.message.reply_text(f"Error: {str(e)[:200]}")
