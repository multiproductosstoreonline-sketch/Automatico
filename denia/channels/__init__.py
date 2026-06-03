import os
import json
import threading
from denia.agent import Agent
from denia.knowledge_base import KnowledgeBase


class Channel:
    def __init__(self, name):
        self.name = name
        self.agent = None
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def handle_message(self, user_id, message):
        raise NotImplementedError


class ChannelManager:
    def __init__(self, provider="copilot"):
        self.provider = provider
        self.channels = {}
        self.kb = KnowledgeBase()
        self._lock = threading.Lock()

    def register(self, channel):
        channel.agent = Agent(self.kb, self.provider)
        self.channels[channel.name] = channel

    def start_all(self):
        for name, ch in self.channels.items():
            print(f"Iniciando canal {name}...")
            t = threading.Thread(target=ch.start, daemon=True)
            t.start()

    def stop_all(self):
        for ch in self.channels.values():
            ch.stop()

    def process_message(self, channel_name, user_id, message):
        ch = self.channels.get(channel_name)
        if not ch:
            return "Canal no encontrado"
        with self._lock:
            result = ch.agent.chat(message)
        return result

    @staticmethod
    def load_config():
        path = os.path.expanduser("~/.config/denia/channels.json")
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
        return {}
