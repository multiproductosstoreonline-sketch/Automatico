import os
import json
import time
import re
from denia.channels import Channel

WHATSAPP_WEB = "https://web.whatsapp.com"
SESSION_FILE = os.path.expanduser("~/.config/denia/whatsapp_session.json")


class WhatsAppChannel(Channel):
    def __init__(self):
        super().__init__("whatsapp")
        self.page = None
        self.browser = None
        self.playwright = None
        self.known_chats = {}

    def start(self):
        print("[WhatsApp] Iniciando sesión de WhatsApp Web...")
        print("[WhatsApp] Escanea el código QR en la ventana que se abrirá.")
        print("[WhatsApp] La sesión se guardará para futuros usos.")

        from playwright.sync_api import sync_playwright

        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=False)
        self.page = self.browser.new_page()

        # Restaurar sesión guardada
        if os.path.exists(SESSION_FILE):
            with open(SESSION_FILE) as f:
                data = json.load(f)
            self.page.add_init_script(f"""
                localStorage.setItem('WABrowserId', '{data.get('WABrowserId', '')}');
                localStorage.setItem('WASecretBundle', '{data.get('WASecretBundle', '')}');
                localStorage.setItem('WAToken1', '{data.get('WAToken1', '')}');
                localStorage.setItem('WAToken2', '{data.get('WAToken2', '')}');
            """)
            print("[WhatsApp] Sesión restaurada.")

        self.page.goto(WHATSAPP_WEB)
        print("[WhatsApp] Esperando conexión (escanea QR si es necesario)...")
        self.page.wait_for_selector("canvas", timeout=15000)
        print("[WhatsApp] QR mostrado. Escanea con tu teléfono.")

        try:
            self.page.wait_for_selector("[data-testid='chat-list']", timeout=120000)
            print("[WhatsApp] ¡Conectado!")
        except:
            print("[WhatsApp] ERROR: No se pudo conectar. Revisa el QR.")

        # Guardar sesión
        self._save_session()

        # Loop de mensajes
        self._poll_messages()

    def _save_session(self):
        try:
            data = self.page.evaluate("""() => {
                return {
                    WABrowserId: localStorage.getItem('WABrowserId'),
                    WASecretBundle: localStorage.getItem('WASecretBundle'),
                    WAToken1: localStorage.getItem('WAToken1'),
                    WAToken2: localStorage.getItem('WAToken2'),
                }
            }""")
            os.makedirs(os.path.dirname(SESSION_FILE), exist_ok=True)
            with open(SESSION_FILE, "w") as f:
                json.dump(data, f)
        except:
            pass

    def _poll_messages(self):
        print("[WhatsApp] Monitoreando mensajes entrantes...")
        last_count = 0

        while self.running:
            try:
                chats = self.page.query_selector_all("[data-testid='chat-list'] > div")
                current_count = len(chats)

                if current_count > last_count:
                    last_chat = chats[0]
                    last_chat.click()
                    time.sleep(1)

                    messages = self.page.query_selector_all("[data-testid='conversation-panel-messages'] [data-testid='message']")
                    if messages:
                        last_msg = messages[-1]
                        text_el = last_msg.query_selector("[data-testid='message-text']")
                        if text_el:
                            text = text_el.inner_text().strip()
                            sender_el = last_msg.query_selector("[data-testid='message-author']")
                            sender = sender_el.inner_text().strip() if sender_el else "unknown"

                            if sender != "unknown":
                                print(f"[WhatsApp] {sender}: {text[:50]}...")
                                response = self.agent.chat(text)
                                # Responder
                                reply_box = self.page.query_selector("[data-testid='conversation-compose-box-input']")
                                if reply_box:
                                    reply_box.fill(response[:500])
                                    self.page.keyboard.press("Enter")
                                    print(f"[WhatsApp] Respondido: {response[:50]}...")
                                time.sleep(2)

                last_count = current_count
                time.sleep(3)
            except Exception as e:
                time.sleep(5)

    def send_message(self, contact, text):
        if not self.page:
            return False
        try:
            search_box = self.page.query_selector("[data-testid='chat-list-search']")
            if search_box:
                search_box.fill(contact)
                time.sleep(1)
                self.page.keyboard.press("Enter")
                time.sleep(1)

            reply_box = self.page.query_selector("[data-testid='conversation-compose-box-input']")
            if reply_box:
                reply_box.fill(text[:500])
                self.page.keyboard.press("Enter")
                return True
            return False
        except:
            return False
