"""Carregamento e acesso à configuração do mapper.

Precedência: ``--config`` → ``MAPPER_CONFIG``/``MAPPER_CONFIG`` → seção ``mapper``
(ou ``mapper`` legada) do ``crivonansky.json`` + overlay → ``workspace/mapper.yaml``
(ou ``mapper.yaml`` legado). O ``--config`` continua aceitando YAML para instalações
antigas.
"""

import json
import os

from .paths import MAPPER_HOME, WORKSPACE

# Raiz do plugin (commands/complements/mapper), onde vivem venv/workspace.
PLUGIN_ROOT = str(MAPPER_HOME)

# Configuração legada gerada pelo instalador antigo.
DEFAULT_WORKSPACE = (
    os.environ.get("MAPPER_WORKSPACE")
    or os.environ.get("HARNESS_WORKSPACE")
    or str(WORKSPACE)
)
LEGACY_CONFIG = os.path.join(DEFAULT_WORKSPACE, "mapper.yaml")
LEGACY_HARNESS_CONFIG = os.path.join(DEFAULT_WORKSPACE, "harness.yaml")


class ConfigError(Exception):
    pass


def _env(*names: str) -> str | None:
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return None


def default_config_path() -> str:
    """Arquivo de configuração padrão (``crivonansky.json`` da raiz)."""
    return _env("MAPPER_CONFIG", "MAPPER_CONFIG") or _root_config_path()


def _root_config_path() -> str:
    from core.packs.config import config_path

    return str(config_path())


def _read_yaml(path: str) -> dict:
    """Leitura legada de YAML (só existe se PyYAML estiver instalado)."""
    try:
        import yaml
    except ModuleNotFoundError as exc:  # noqa: BLE001 - dependência opcional
        raise ConfigError(
            f"configuração YAML legada em {path} requer PyYAML; rode "
            "`/mapper install --force` para gerar a seção em crivonansky.local.json"
        ) from exc
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"configuração inválida em {path}")
    return data


def _read_json(path: str) -> dict | None:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _json_section(path: str) -> dict | None:
    """Seção ``mapper`` (ou ``mapper`` legada) de um JSON."""
    data = _read_json(path)
    if data is None:
        return None
    for key in ("mapper", "mapper"):
        section = data.get(key)
        if isinstance(section, dict):
            return section
    if "workspace" in data:
        return data
    return None


def _from_file(path: str) -> dict:
    if path.lower().endswith((".yaml", ".yml")):
        data = _read_yaml(path)
    else:
        data = _json_section(path)
        if data is None:
            # JSON sem a seção ``mapper``/``mapper`` ou sem extensão: tenta YAML.
            try:
                data = _read_yaml(path)
            except Exception as exc:  # noqa: BLE001 - mensagem única abaixo
                raise ConfigError(
                    f"configuração do mapper não encontrada em {path}"
                ) from exc
    data = dict(data)
    data["_path"] = os.path.abspath(path)
    return data


def _from_root_config() -> dict | None:
    """Seção ``mapper`` (ou ``harness`` legada) já com o overlay local."""
    from core.packs.config import config_path, load_config as load_root

    path = str(config_path())
    root = load_root()
    section = root.get("mapper")
    if not isinstance(section, dict):
        section = root.get("harness")
    if not isinstance(section, dict):
        return None
    section = dict(section)
    section["_path"] = os.path.abspath(path)
    return section


def root_section_exists() -> bool:
    """Há uma seção ``mapper``/``mapper`` na config raiz (base + overlay)?"""
    try:
        return _from_root_config() is not None
    except Exception:  # noqa: BLE001 - config raiz é opcional
        return False


def _is_root_config(path: str) -> bool:
    """``path`` é o ``crivonansky.json`` da raiz (que tem overlay local)?"""
    try:
        return os.path.abspath(path) == os.path.abspath(_root_config_path())
    except Exception:  # noqa: BLE001 - config raiz é opcional
        return False


def load_config(path: str | None = None) -> dict:
    if path:
        if not os.path.isfile(path):
            raise ConfigError(f"configuração não encontrada: {path}")
        # O caminho explícito da config raiz também precisa do overlay local
        # (``crivonansky.local.json``), onde a seção ``mapper`` costuma ficar.
        if _is_root_config(path):
            data = _from_root_config()
            if data is not None:
                return data
        return _from_file(path)

    env = _env("MAPPER_CONFIG", "MAPPER_CONFIG")
    if env:
        if not os.path.isfile(env):
            raise ConfigError(f"configuração não encontrada: {env}")
        return _from_file(env)

    data = _from_root_config()
    if data is not None:
        return data

    for legacy in (LEGACY_CONFIG, LEGACY_HARNESS_CONFIG):
        if os.path.isfile(legacy):
            return _from_file(legacy)

    raise ConfigError(
        "configuração do mapper não encontrada. Rode '/mapper install' ou "
        "defina a seção 'mapper' no crivonansky.json (ou MAPPER_CONFIG)."
    )


def _base_dir(config: dict) -> str:
    return os.path.dirname(os.path.abspath(config.get("_path") or default_config_path()))


def resolve_path(config: dict, value: str | None) -> str | None:
    """Resolve caminhos relativos ao diretório do arquivo de configuração."""
    if not value:
        return value
    if os.path.isabs(value):
        return os.path.abspath(value)
    return os.path.abspath(os.path.join(_base_dir(config), value))


def get_workspace(config: dict) -> str:
    workspace = config.get("workspace")
    if not workspace:
        raise ConfigError("campo 'workspace' ausente na configuração do mapper")
    workspace = resolve_path(config, workspace)
    os.makedirs(workspace, exist_ok=True)
    return workspace


def get_output(config: dict) -> dict:
    return config.get("output") or {}


def get_tool(config: dict, *keys: str) -> str | None:
    node = config.get("tools") or {}
    for key in keys:
        node = node.get(key) if isinstance(node, dict) else None
        if node is None:
            return None
    return node


def get_tool_path(config: dict, *keys: str) -> str | None:
    """Como get_tool, mas resolve caminhos relativos ao arquivo de config."""
    value = get_tool(config, *keys)
    if not value:
        return value
    if os.path.isabs(value) or "/" in value or "\\" in value or value.lower().endswith(".exe"):
        return resolve_path(config, value)
    return value


def get_legacy(config: dict, key: str, default=None):
    return (config.get("legacy") or {}).get(key, default)


def get_legacy_path(config: dict, key: str, default=None):
    return resolve_path(config, get_legacy(config, key, default))
