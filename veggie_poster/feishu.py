"""飞书电子表格读取。"""
from __future__ import annotations

import re
from urllib.parse import quote

import requests

BASE_URL = "https://open.feishu.cn/open-apis"


class FeishuError(Exception):
    """飞书接口调用失败。"""


def _session() -> requests.Session:
    # 本机可能配置了代理，直连飞书更稳定
    s = requests.Session()
    s.trust_env = False
    s.timeout = 30
    return s


def get_token(app_id: str, app_secret: str) -> str:
    try:
        resp = _session().post(
            f"{BASE_URL}/auth/v3/tenant_access_token/internal",
            json={"app_id": app_id, "app_secret": app_secret},
        )
        data = resp.json()
    except requests.RequestException as exc:
        raise FeishuError(f"连接飞书失败，无法获取 access_token：{exc}") from exc
    except ValueError as exc:
        raise FeishuError(f"飞书返回了无法解析的内容（HTTP {resp.status_code}）") from exc
    if data.get("code") != 0 or not data.get("tenant_access_token"):
        raise FeishuError(f"获取 access_token 失败：{data.get('code')} {data.get('msg')}")
    return data["tenant_access_token"]


def _read_chunk(token: str, app_token: str, rng: str) -> list[list[str]]:
    url = (
        f"{BASE_URL}/sheets/v2/spreadsheets/{app_token}/values/{quote(rng, safe='')}"
        "?valueRenderOption=FormattedValue&dateTimeRenderOption=FormattedString"
    )
    try:
        resp = _session().get(url, headers={"Authorization": f"Bearer {token}"})
        data = resp.json()
    except requests.RequestException as exc:
        raise FeishuError(f"读取表格失败：{exc}") from exc
    except ValueError as exc:
        raise FeishuError(f"飞书返回了无法解析的内容（HTTP {resp.status_code}）") from exc
    if data.get("code") != 0:
        raise FeishuError(f"读取表格失败：{data.get('code')} {data.get('msg')}（请确认应用已授权该表格）")
    values = (data.get("data") or {}).get("valueRange", {}).get("values") or []
    return [[("" if c is None else str(c)).strip() for c in row] for row in values]


def read_sheet(token: str, app_token: str, range_str: str, chunk_rows: int = 5000) -> list[list[str]]:
    """按范围（如 `130168!A1:Z60000`）分段读取整张表，直到数据读完后提前结束。"""
    m = re.fullmatch(r"([^!]+)![A-Z]+(\d+):([A-Z]+)(\d+)", range_str)
    if not m:
        raise FeishuError(f"SHEET_RANGE 格式不正确：{range_str}，应形如 130168!A1:Z60000")
    sheet, start_row, end_col, end_row = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
    merged: list[list[str]] = []
    cursor = start_row
    while cursor <= end_row:
        stop = min(cursor + chunk_rows - 1, end_row)
        part = _read_chunk(token, app_token, f"{sheet}!A{cursor}:{end_col}{stop}")
        merged.extend(part)
        if len(part) < stop - cursor + 1:
            break
        cursor = stop + 1
    # 去掉末尾全空行
    while merged and not any(merged[-1]):
        merged.pop()
    return merged
