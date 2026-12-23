"""读取并校验 .env 与 config.yaml。"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from dotenv import dotenv_values


def _app_root() -> Path:
    """返回运行时可读写配置/资源的根目录。

    打包成 exe 后（PyInstaller），.env / config.yaml / assets / output 应放在
    可执行文件同级目录，便于同事编辑与随包分发；开发态则沿用源码目录。
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


PROJECT_ROOT = _app_root()

REQUIRED_ENV = ("FEISHU_APP_ID", "FEISHU_APP_SECRET", "SHEET_APP_TOKEN", "SHEET_RANGE")
REQUIRED_COLUMNS = ("base", "date", "weekday", "type", "package", "dish", "weight")


class ConfigError(Exception):
    """配置缺失或不合法。"""


def load_env() -> dict[str, str]:
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        raise ConfigError(f"未找到 {env_path}，请复制 .env.example 为 .env 并填写飞书凭证。")
    env = {k: (v or "").strip() for k, v in dotenv_values(env_path).items()}
    missing = [k for k in REQUIRED_ENV if not env.get(k)]
    if missing:
        raise ConfigError(f".env 缺少配置项：{', '.join(missing)}")
    return env


def load_config() -> dict:
    cfg_path = PROJECT_ROOT / "config.yaml"
    if not cfg_path.exists():
        raise ConfigError(f"未找到 {cfg_path}")
    with cfg_path.open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}

    cols = cfg.get("columns") or {}
    missing = [k for k in REQUIRED_COLUMNS if not cols.get(k)]
    if missing:
        raise ConfigError(f"config.yaml 的 columns 缺少：{', '.join(missing)}")

    packages = cfg.get("packages") or {}
    if not packages:
        raise ConfigError("config.yaml 的 packages 不能为空。")

    posters = cfg.get("posters") or []
    if not posters:
        raise ConfigError("config.yaml 的 posters 不能为空。")
    for poster in posters:
        for section in poster.get("sections") or []:
            for row in section.get("layout") or []:
                for code in row:
                    if code not in packages:
                        raise ConfigError(
                            f"海报「{poster.get('name')}」的 layout 里出现了未定义的套餐编码：{code}"
                        )
    return cfg
