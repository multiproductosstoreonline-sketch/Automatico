import os
import json
import requests

GROQ_API_KEY_ENV = "GROQ_API_KEY"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def get_groq_key():
    key = os.environ.get(GROQ_API_KEY_ENV)
    if key:
        return key
    config_path = os.path.expanduser("~/.config/denia/providers.json")
    if os.path.exists(config_path):
        with open(config_path) as f:
            cfg = json.load(f)
        return cfg.get("groq", {}).get("api_key", "")
    return ""


GITHUB_COPILOT_TOKEN = ""
copilot_token_path = os.path.expanduser("~/.local/share/opencode/auth.json")
if os.path.exists(copilot_token_path):
    try:
        with open(copilot_token_path) as f:
            auth_data = json.load(f)
        gh = auth_data.get("github-copilot", {})
        GITHUB_COPILOT_TOKEN = gh.get("access", "")
    except:
        pass


PROVIDERS = {
    "copilot": {
        "name": "GitHub Copilot",
        "base_url": "https://api.githubcopilot.com",
        "api_key": GITHUB_COPILOT_TOKEN,
        "models": {
            "gpt-5.5": "GPT-5.5",
            "gpt-5.4": "GPT-5.4",
            "gpt-5.4-mini": "GPT-5.4 mini",
            "gpt-5-mini": "GPT-5 mini",
            "gpt-5.2-codex": "GPT-5.2-Codex",
            "claude-opus-4.8": "Claude Opus 4.8",
            "claude-opus-4.7": "Claude Opus 4.7",
            "claude-sonnet-4.6": "Claude Sonnet 4.6",
            "claude-haiku-4.5": "Claude Haiku 4.5",
            "gemini-3.1-pro-preview": "Gemini 3.1 Pro",
            "gemini-3.5-flash": "Gemini 3.5 Flash",
        },
        "default_model": "gpt-4o-2024-11-20",
    },
    "groq": {
        "name": "Groq (gratis)",
        "base_url": GROQ_BASE_URL,
        "api_key": get_groq_key(),
        "models": {
            "llama-3.3-70b-versatile": "Llama 3.3 70B",
            "llama-3.1-8b-instant": "Llama 3.1 8B (rápido)",
            "mixtral-8x7b-32768": "Mixtral 8x7B",
            "gemma2-9b-it": "Gemma 2 9B",
        },
        "default_model": "llama-3.3-70b-versatile",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "models": {
            "gpt-4o": "GPT-4o",
            "gpt-4o-mini": "GPT-4o Mini",
        },
        "default_model": "gpt-4o-mini",
    },
    "anthropic": {
        "name": "Anthropic",
        "base_url": "",
        "api_key": "",
        "models": {
            "claude-sonnet-4-20250514": "Claude Sonnet 4",
            "claude-haiku-3-5-20241022": "Claude Haiku 3.5",
        },
        "default_model": "claude-sonnet-4-20250514",
    },
    "local": {
        "name": "Local (Qwen2.5-0.5B)",
        "base_url": "",
        "api_key": "",
        "models": {
            "qwen-0.5b": "Qwen2.5 0.5B (local)",
        },
        "default_model": "qwen-0.5b",
    },
}


class LLMProvider:
    def __init__(self, provider_name="groq", model=None, local_generator=None):
        self.provider_name = provider_name
        self.config = PROVIDERS.get(provider_name, PROVIDERS["groq"])
        self.model = model or self.config["default_model"]
        self.api_key = self.config["api_key"]
        self.base_url = self.config["base_url"]
        self.local_generator = local_generator
        self._load_api_key()

    def _load_api_key(self):
        if self.api_key:
            return
        key = os.environ.get(f"{self.provider_name.upper()}_API_KEY", "")
        if key:
            self.api_key = key

    @property
    def available(self):
        if self.provider_name == "local":
            return True
        return bool(self.api_key)

    def chat(self, messages, tools=None, max_tokens=500, temperature=0.7):
        if self.provider_name == "local":
            return self._chat_local(messages, max_tokens)

        if self.provider_name == "anthropic":
            return self._chat_anthropic(messages, tools, max_tokens, temperature)

        return self._chat_openai_compat(messages, tools, max_tokens, temperature)

    def _chat_openai_compat(self, messages, tools=None, max_tokens=500, temperature=0.7):
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        kwargs = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        resp = client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message

        result = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ]
        return result

    def _chat_anthropic(self, messages, tools=None, max_tokens=500, temperature=0.7):
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key)
        system = ""
        anthro_messages = []
        for m in messages:
            if m["role"] == "system":
                system += m["content"] + "\n"
            else:
                anthro_messages.append({"role": m["role"], "content": m["content"]})

        kwargs = {
            "model": self.model,
            "messages": anthro_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system.strip():
            kwargs["system"] = system.strip()
        if tools:
            kwargs["tools"] = [
                {
                    "name": t["function"]["name"],
                    "description": t["function"].get("description", ""),
                    "input_schema": t["function"]["parameters"],
                }
                for t in tools
            ]

        resp = client.messages.create(**kwargs)
        content = ""
        tool_calls = []
        for block in resp.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {"name": block.name, "arguments": json.dumps(block.input)},
                })

        result = {"role": "assistant", "content": content}
        if tool_calls:
            result["tool_calls"] = tool_calls
        return result

    def _chat_local(self, messages, max_tokens=100):
        if self.local_generator is None:
            from denia.generator import Generator
            self.local_generator = Generator()
        answer = self.local_generator.generate_chat(messages, max_new=min(max_tokens, 100))
        return {"role": "assistant", "content": answer}

    @staticmethod
    def format_tools(tool_registry, tool_names=None):
        schemas = []
        for name, info in tool_registry.items():
            if tool_names and name not in tool_names:
                continue
            schemas.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": info.get("description", ""),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            k: {"type": v.get("type", "string"), "description": v.get("description", "")}
                            for k, v in info.get("parameters", {}).items()
                        },
                        "required": [k for k, v in info.get("parameters", {}).items() if v.get("required", False)],
                    },
                },
            })
        return schemas


def list_providers():
    return {k: v["name"] for k, v in PROVIDERS.items()}


def set_api_key(provider, key):
    os.makedirs(os.path.expanduser("~/.config/denia"), exist_ok=True)
    config_path = os.path.expanduser("~/.config/denia/providers.json")
    cfg = {}
    if os.path.exists(config_path):
        with open(config_path) as f:
            cfg = json.load(f)
    if provider not in cfg:
        cfg[provider] = {}
    cfg[provider]["api_key"] = key
    with open(config_path, "w") as f:
        json.dump(cfg, f, indent=2)
    PROVIDERS[provider]["api_key"] = key
    print(f"✓ API key guardada para {provider}")
