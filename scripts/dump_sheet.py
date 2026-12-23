"""只读工具：打印表头、各关键列的取值和发货日期，用于核对表格结构。

用法：.venv\\Scripts\\python.exe -X utf8 scripts\\dump_sheet.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from veggie_poster import feishu  # noqa: E402
from veggie_poster.config import load_config, load_env  # noqa: E402
from veggie_poster.extract import available_dates, locate_header, to_rows  # noqa: E402


def main() -> None:
    env = load_env()
    cfg = load_config()
    token = feishu.get_token(env["FEISHU_APP_ID"], env["FEISHU_APP_SECRET"])
    values = feishu.read_sheet(token, env["SHEET_APP_TOKEN"], env["SHEET_RANGE"])
    header_idx, _ = locate_header(values, cfg["columns"])
    print(f"共 {len(values)} 行；表头在第 {header_idx + 1} 行：")
    print("  " + " | ".join(c for c in values[header_idx] if c))

    rows = to_rows(values, cfg["columns"])
    print(f"有效数据行：{len(rows)}")
    for key, label in (("base", "发货基地"), ("type", "份额类型"), ("package", "套餐信息"), ("weekday", "发货时间")):
        counter = Counter(getattr(r, key) for r in rows)
        print(f"{label}：" + "、".join(f"{k}({v})" for k, v in counter.most_common()))
    dates = available_dates(rows)
    print(f"发货日期：共 {len(dates)} 天，{dates[0]} ~ {dates[-1]}")
    print("最近 10 天：" + "、".join(d.isoformat() for d in dates[-10:]))

    # 指定日期（或默认最近一天）时，打印该日全部行的非空单元格
    show = None
    if len(sys.argv) > 1:
        from datetime import date

        show = date.fromisoformat(sys.argv[1])
    else:
        show = dates[-1] if dates else None
    if show is not None:
        header = values[header_idx]
        print(f"\n==== {show} 的行（列名:值）====")
        for r, raw in zip(rows, values[header_idx + 1 :]):
            if r.date == show.isoformat():
                cells = [f"{header[i]}:{c}" for i, c in enumerate(raw) if c]
                print(f"  第{r.row_no}行 " + " | ".join(cells))


if __name__ == "__main__":
    main()
