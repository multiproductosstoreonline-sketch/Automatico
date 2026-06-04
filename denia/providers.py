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


GITHUB_COPILOT_TOKEN = os.environ.get("COPILOT_TOKEN", "")
if not GITHUB_COPILOT_TOKEN:
    COPILOT_AUTH_PATHS = [
        "~/.local/share/opencode/auth.json",
        "~/.config/opencode/auth.json",
        "~/.opencode/auth.json",
        "~/Library/Application Support/opencode/auth.json",
        "~/.vscode/auth.json",
        "~/.config/github-copilot/auth.json",
        "~/AppData/Local/opencode/auth.json",
        "~/.config/github-copilot/hosts.json",
    ]
    for _cp in COPILOT_AUTH_PATHS:
        _p = os.path.expanduser(_cp)
        if os.path.exists(_p):
            try:
                with open(_p) as f:
                    auth_data = json.load(f)
                gh = auth_data.get("github-copilot", {})
                token = gh.get("access", "")
                if not token and "token" in auth_data:
                    token = auth_data["token"]
                if token:
                    GITHUB_COPILOT_TOKEN = token
                    break
            except:
                pass


PROVIDERS = {
    "copilot": {
        "name": "GitHub Copilot",
        "base_url": "https://api.githubcopilot.com",
        "api_key": GITHUB_COPILOT_TOKEN,
        "models": {
            "gpt-5.5": "GPT-5.5 (latest)",
            "gpt-5.4": "GPT-5.4",
            "gpt-5.4-mini": "GPT-5.4 Mini",
            "gpt-5-mini": "GPT-5 Mini",
            "gpt-5.2-codex": "GPT-5.2 Codex",
            "gpt-4.1": "GPT-4.1",
            "gpt-4.1-mini": "GPT-4.1 Mini",
            "gpt-4.1-nano": "GPT-4.1 Nano",
            "gpt-4o-2024-11-20": "GPT-4o (legacy)",
            "claude-opus-4.8": "Claude Opus 4.8",
            "claude-opus-4.7": "Claude Opus 4.7",
            "claude-sonnet-4.7": "Claude Sonnet 4.7",
            "claude-sonnet-4.6": "Claude Sonnet 4.6",
            "claude-haiku-4.5": "Claude Haiku 4.5",
            "gemini-3.5-flash": "Gemini 3.5 Flash",
            "gemini-3.1-pro": "Gemini 3.1 Pro",
            "gemini-3.1-flash": "Gemini 3.1 Flash",
        },
        "default_model": "gpt-4.1",
    },
    "groq": {
        "name": "Groq (gratis)",
        "base_url": GROQ_BASE_URL,
        "api_key": get_groq_key(),
        "models": {
            "llama-4-scout-17b-16e-instruct": "Llama 4 Scout 17B",
            "llama-4-maverick-17b-128e-instruct": "Llama 4 Maverick 17B",
            "llama-3.3-70b-versatile": "Llama 3.3 70B",
            "llama-3.1-8b-instant": "Llama 3.1 8B (rápido)",
            "deepseek-r1-distill-llama-70b": "DeepSeek R1 70B",
            "qwen-2.5-32b": "Qwen 2.5 32B",
            "qwen-2.5-coder-32b": "Qwen 2.5 Coder 32B",
            "mixtral-8x7b-32768": "Mixtral 8x7B",
            "gemma2-9b-it": "Gemma 2 9B",
        },
        "default_model": "llama-4-scout-17b-16e-instruct",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "models": {
            "gpt-4.1": "GPT-4.1",
            "gpt-4.1-mini": "GPT-4.1 Mini",
            "gpt-4.1-nano": "GPT-4.1 Nano",
            "gpt-4o": "GPT-4o",
            "gpt-4o-mini": "GPT-4o Mini",
            "o4-mini": "o4-mini (razonamiento)",
            "o3": "o3 (razonamiento)",
            "o3-mini": "o3-mini (razonamiento rápido)",
        },
        "default_model": "gpt-4.1-mini",
    },
    "anthropic": {
        "name": "Anthropic",
        "base_url": "",
        "api_key": "",
        "models": {
            "claude-sonnet-4-20250514": "Claude Sonnet 4",
            "claude-opus-4-20250514": "Claude Opus 4",
            "claude-sonnet-4-20241022": "Claude Sonnet 4 (oct)",
            "claude-haiku-3-5-20241022": "Claude Haiku 3.5",
        },
        "default_model": "claude-sonnet-4-20250514",
    },
    "ollama": {
        "name": "Ollama (local, recomendado)",
        "base_url": "http://localhost:11434/v1",
        "api_key": "ollama",
        "models": {
            "llama3.2:latest": "Llama 3.2 (3B, rápido)",
            "llama3.1:latest": "Llama 3.1 (8B, recomendado)",
            "llama3:latest": "Llama 3 (8B)",
            "qwen2.5:latest": "Qwen 2.5 (7B)",
            "qwen2.5-coder:latest": "Qwen 2.5 Coder (7B)",
            "mistral:latest": "Mistral (7B)",
            "phi4:latest": "Phi-4 (14B)",
            "deepseek-r1:latest": "DeepSeek R1 (7B)",
            "gemma2:latest": "Gemma 2 (9B)",
        },
        "default_model": "llama3.2:latest",
    },
    "local": {
        "name": "Local (transformers)",
        "base_url": "",
        "api_key": "",
        "models": {
            "qwen-0.5b": "Qwen2.5 0.5B (rápido)",
            "qwen-1.5b": "Qwen2.5 1.5B",
            "qwen-3b": "Qwen2.5 3B",
            "qwen-7b": "Qwen2.5 7B",
            "phi-3-mini": "Phi-3 Mini 3.8B",
            "phi-3-small": "Phi-3 Small 7B",
            "gemma-2-2b": "Gemma 2 2B",
            "gemma-2-9b": "Gemma 2 9B",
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

        if self.provider_name == "ollama":
            return self._chat_ollama(messages, tools, max_tokens, temperature)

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
