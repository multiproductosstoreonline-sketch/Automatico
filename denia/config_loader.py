import os
import json
import copy

CONFIG_DIR = os.path.expanduser("~/.config/denia")
GLOBAL_CONFIG_PATH = os.path.join(CONFIG_DIR, "denia.json")
PROJECT_CONFIG_FILES = ["denia.json", "denia.jsonc", ".denia.json"]

DEFAULT_CONFIG = {
    "$schema": "https://denia.ai/config.json",
    "provider": {
        "default": "copilot",
        "copilot": {
            "enabled": True,
            "model": "gpt-4.1",
            "options": {}
        },
        "groq": {
            "enabled": False,
            "api_key": "",
            "model": "llama-4-scout-17b-16e-instruct",
            "options": {}
        },
        "openai": {
            "enabled": False,
            "api_key": "",
            "model": "gpt-4.1-mini",
            "options": {}
        },
        "anthropic": {
            "enabled": False,
            "api_key": "",
            "model": "claude-sonnet-4-20250514",
            "options": {}
        },
        "local": {
            "enabled": True,
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "options": {}
        }
    },
    "agent": {
        "mode": "normal",
        "max_iterations": 15,
        "max_iterations_without_progress": 5,
        "auto_reflection": True,
        "loop_detection": True,
        "episodic_memory": True
    },
    "tools": {
        "bash": {"enabled": True, "timeout": 120},
        "python": {"enabled": True, "timeout": 120},
        "web_fetch": {"enabled": True, "timeout": 30},
        "web_search": {"enabled": True},
        "file_read": {"enabled": True},
        "file_write": {"enabled": True},
        "file_list": {"enabled": True},
        "file_edit": {"enabled": True},
        "knowledge_add": {"enabled": True},
        "knowledge_search": {"enabled": True},
        "knowledge_stats": {"enabled": True},
        "browser": {"enabled": True},
        "git": {"enabled": True},
        "system_info": {"enabled": True},
        "process": {"enabled": True},
        "clipboard": {"enabled": True},
        "datetime": {"enabled": True},
        "calculate": {"enabled": True},
        "think": {"enabled": True}
    },
    "skills": {
        "paths": ["~/.config/denia/skills"],
        "auto_load": True
    },
    "projects": {},
    "ui": {
        "language": "es",
        "colors": True,
        "show_tool_calls": True,
        "show_thinking": True,
        "compact_mode": False
    },
    "knowledge": {
        "embedding_model": "all-MiniLM-L6-v2",
        "chunk_size": 512,
        "chunk_overlap": 32,
        "max_context_chunks": 5,
        "auto_learn": True
    }
}


def deep_merge(base, override):
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def find_project_config(start_dir=None):
    if start_dir is None:
        start_dir = os.getcwd()
    dirs_checked = []
    current = os.path.abspath(start_dir)
    while True:
        dirs_checked.append(current)
        for fname in PROJECT_CONFIG_FILES:
            path = os.path.join(current, fname)
            if os.path.isfile(path):
                return path, dirs_checked
        parent = os.path.dirname(current)
        if parent == current:
            return None, dirs_checked
        current = parent


def load_json_file(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path) as f:
            content = f.read()
        if path.endswith(".jsonc"):
            import re
            content = re.sub(r"//.*", "", content)
            content = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)
        return json.loads(content)
    except (json.JSONDecodeError, OSError) as e:
        print(f"[DenIA] ⚠ Error loading config {path}: {e}")
        return None


def load_config(project_dir=None):
    config = copy.deepcopy(DEFAULT_CONFIG)

    global_cfg = load_json_file(GLOBAL_CONFIG_PATH)
    if global_cfg:
        config = deep_merge(config, global_cfg)

    proj_path, _ = find_project_config(project_dir)
    if proj_path and proj_path != GLOBAL_CONFIG_PATH:
        proj_cfg = load_json_file(proj_path)
        if proj_cfg:
            config = deep_merge(config, proj_cfg)

    return config


def save_config(config, path=None):
    if path is None:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        path = GLOBAL_CONFIG_PATH
    with open(path, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def get_active_provider(config):
    provider_name = config.get("provider", {}).get("default", "copilot")
    providers = config.get("provider", {})
    prov = providers.get(provider_name, {})
    return provider_name, prov


def get_project_config(project_name, config=None):
    if config is None:
        config = load_config()
    return config.get("projects", {}).get(project_name, {})
