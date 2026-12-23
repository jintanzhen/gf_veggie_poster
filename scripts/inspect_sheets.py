"""只读工具：列出电子表格的全部工作表，并可打印某个工作表的内容。

用法：
  .venv\\Scripts\\python.exe -X utf8 scripts\\inspect_sheets.py                 # 列出工作表
  .venv\\Scripts\\python.exe -X utf8 scripts\\inspect_sheets.py <工作表名> [行数]  # 打印该表内容
"""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from veggie_poster import feishu  # noqa: E402
from veggie_poster.config import load_env  # noqa: E402

BASE = "https://open.feishu.cn/open-apis"


def _session(token: str) -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    s.headers["Authorization"] = f"Bearer {token}"
    return s


def main() -> None:
    env = load_env()
    token = feishu.get_token(env["FEISHU_APP_ID"], env["FEISHU_APP_SECRET"])
    s = _session(token)
    app_token = env["SHEET_APP_TOKEN"]

    info = s.get(f"{BASE}/sheets/v3/spreadsheets/{app_token}/sheets/query").json()
    sheets = info["data"]["sheets"]
    for sh in sheets:
        print(sh["sheet_id"], sh["title"], sh.get("grid_properties"))
    if len(sys.argv) < 2:
        return

    title = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    sheet_id = next(sh["sheet_id"] for sh in sheets if sh["title"] == title)
    rows = feishu.read_sheet(token, app_token, f"{sheet_id}!A1:Z{limit}")
    print(f"\n==== {title}（{sheet_id}）共 {len(rows)} 行 ====")
    for i, row in enumerate(rows, start=1):
        if any(row):
            cells = [f"{chr(65 + j)}:{c}" for j, c in enumerate(row) if c]
            print(f"{i}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
