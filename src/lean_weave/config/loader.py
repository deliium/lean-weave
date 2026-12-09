"""Safe YAML IO. MVP project root is the current working directory."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import ValidationError

from lean_weave.config.models import AppConfig
from lean_weave.errors import ConfigError, LeanWeaveError
from lean_weave.logging_setup import get_logger
from lean_weave.scoped_fs import MissingPath, UnsafePath, directory_chain, read_regular_file

DEFAULT_CONFIG_PATH = Path(".lean-weave/config.yaml")
MAX_SCOPED_CONFIG_BYTES = 1_048_576
log = get_logger("config")


@dataclass
class LoadedConfig:
    config: AppConfig
    source: Path | None
    warnings: list[str] = field(default_factory=list)


def resolve_state_dir(config: AppConfig) -> Path:
    try:
        root = Path.cwd().resolve()
        state = (root / config.workflow.state_dir).resolve()
        if not state.is_relative_to(root):
            raise ConfigError("Invalid configuration field: workflow.state_dir (outside project root)")
        return state
    except (OSError, RuntimeError, ValueError):
        raise ConfigError("Cannot resolve configuration field: workflow.state_dir") from None


def _config_path(path: Path | None) -> Path:
    try:
        return (path if path is not None else Path.cwd() / DEFAULT_CONFIG_PATH).resolve()
    except (OSError, RuntimeError, ValueError):
        raise ConfigError("Cannot resolve configuration path") from None


def _read_scoped_text(source: Path) -> str:
    """Read one canonical host-selected config without following links."""

    if not source.is_absolute():
        raise ConfigError("operator_config_invalid")
    parts = source.parts
    if len(parts) < 2 or parts[0] != source.anchor:
        raise ConfigError("operator_config_invalid")
    try:
        with directory_chain(Path("/"), parts[1:-1]) as dir_fd:
            data = read_regular_file(
                dir_fd, parts[-1], max_bytes=MAX_SCOPED_CONFIG_BYTES
            )
    except MissingPath:
        raise ConfigError("operator_config_unreadable") from None
    except (UnsafePath, OSError):
        raise ConfigError("operator_config_invalid") from None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ConfigError("operator_config_invalid") from None


def _validate(data: dict, source: Path) -> AppConfig:
    try:
        config = AppConfig.model_validate(data)
    except ValidationError as exc:
        # Unknown field names are untrusted input too. Never echo them.
        fields = []
        for error in exc.errors(include_input=False, include_context=False, include_url=False):
            location = error["loc"]
            known = location and location[0] in AppConfig.model_fields
            safe_location = str(location[0]) if known else "<unknown>"
            fields.append(f"{safe_location}: {error['type']}")
        raise ConfigError(f"Invalid configuration {source}: {', '.join(fields)}") from None
    resolve_state_dir(config)
    return config


def load_config(
    path: Path | None = None, *, required: bool = False, scoped: bool = False
) -> LoadedConfig:
    if scoped:
        if path is None:
            raise ConfigError("operator_config_invalid")
        source = path
    else:
        source = _config_path(path)
    try:
        text = _read_scoped_text(source) if scoped else source.read_text(encoding="utf-8")
    except ConfigError:
        raise
    except FileNotFoundError:
        if path is not None or required:
            raise ConfigError(f"Configuration file missing: {source}") from None
        message = "Configuration file absent; using defaults"
        log.warning("[Config.load] %s", message)
        config = AppConfig()
        resolve_state_dir(config)
        log.info("[Config.load] source=defaults path=%s level=%s", source, config.logging.level)
        return LoadedConfig(config, None, [message])
    except (OSError, UnicodeError, ValueError):
        raise ConfigError(f"Cannot read configuration: {source}") from None
    try:
        data = yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError) as exc:
        mark = getattr(exc, "problem_mark", None)
        position = f" line={mark.line + 1} column={mark.column + 1}" if mark else ""
        log.error("[Config.load] invalid YAML path=%s%s", "scoped" if scoped else source, position)
        log.debug("[FIX] YAML parser failure converted to ConfigError")
        if scoped:
            raise ConfigError("operator_config_invalid") from None
        raise ConfigError(f"Invalid YAML: {source}{position}") from None
    if not isinstance(data, dict):
        if scoped:
            raise ConfigError("operator_config_invalid")
        raise ConfigError(f"Configuration root must be a mapping: {source}")
    try:
        config = _validate(data, source)
    except ConfigError:
        log.error(
            "[Config.load] validation failed path=%s",
            "scoped" if scoped else source,
        )
        if scoped:
            raise ConfigError("operator_config_invalid") from None
        raise
    log.debug(
        "[Config.load] path=%s keys=%s",
        "scoped" if scoped else source,
        sorted(set(data) & AppConfig.model_fields.keys()),
    )
    log.debug(
        "[Config.load] tools outcome=ok file_bytes_max=%s scan_bytes_max=%s runtime_s_max=%s checks=%s",
        config.tools.file_bytes_max,
        config.tools.scan_bytes_max,
        config.tools.runtime_s_max,
        len(config.tools.checks),
    )
    log.info(
        "[Config.load] source=%s path=%s level=%s",
        "scoped" if scoped else source,
        "scoped" if scoped else source,
        config.logging.level,
    )
    return LoadedConfig(config, source)


def dump_config(config: AppConfig) -> str:
    return yaml.safe_dump(config.model_dump(mode="json"), sort_keys=False)


def init_config(path: Path | None = None, force: bool = False) -> Path:
    source = _config_path(path)
    try:
        if source.is_dir():
            raise LeanWeaveError(f"Configuration target is a directory: {source}")
        source.parent.mkdir(parents=True, exist_ok=True)
        with source.open("w" if force else "x", encoding="utf-8") as stream:
            stream.write(
                "# lean-weave product configuration (project root: current working directory).\n"
                "# Secrets are environment-only; api_key_env names a variable, not a key.\n"
                + dump_config(AppConfig())
            )
    except FileExistsError:
        raise LeanWeaveError(f"Configuration exists; use --force to replace: {source}") from None
    except (OSError, UnicodeError, ValueError):
        raise LeanWeaveError(f"Cannot write configuration: {source}") from None
    log.info("[Config.init] path=%s force=%s", source, force)
    return source
