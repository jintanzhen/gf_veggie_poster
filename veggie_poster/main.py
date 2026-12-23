"""命令行入口：拉取飞书表格 -> 提取当日数据 -> 渲染海报。"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Callable

from . import feishu
from .config import PROJECT_ROOT, ConfigError, load_config, load_env
from .extract import available_dates, build_posters, select_date_rows, to_rows
from .render import render_html, render_png


def _print_dry_run(posters, target: date, log: Callable[[str], None]) -> None:
    log(f"\n==== {target} 提取结果（dry-run）====")
    for poster in posters:
        log(f"\n【{poster.name}】-> {poster.filename}")
        for sec in poster.sections:
            log(f"  ● {sec.title}｜发货点 {sec.shipping_point}｜{sec.delivery_time}")
            for label, weekday, dates in sec.arrive_rows:
                log(f"     {label}：{weekday} {dates} 预计送达")
            for row in sec.rows:
                for pkg in row:
                    dishes = "、".join(f"{i.name} {i.weight:g}" for i in pkg.items)
                    log(f"     {pkg.title}｜总量 {pkg.total:g}｜{dishes}")


def _resolve_target(rows, arg_date: str | None) -> date:
    dates = available_dates(rows)
    if not dates:
        raise ValueError("表格中没有可识别的发货日期，请检查「发货日期」列。")
    if arg_date:
        try:
            target = date.fromisoformat(arg_date)
        except ValueError as exc:
            raise ValueError("--date 格式应为 YYYY-MM-DD") from exc
        if target not in dates:
            recent = "、".join(d.isoformat() for d in dates[-8:])
            raise ValueError(f"表格里没有 {target} 的数据。表格里最近的发货日期：{recent}")
        return target
    today = date.today()
    if today in dates:
        return today
    recent = "、".join(d.isoformat() for d in dates[-8:])
    hint = ""
    nxt = [d for d in dates if d > today]
    if nxt:
        hint = f"（最近的未来发货日期是 {nxt[0].isoformat()}，可用 --date 指定）"
    raise ValueError(f"表格里没有今天（{today}）的数据，请用 --date YYYY-MM-DD 指定。表格里最近的发货日期：{recent}{hint}")


def list_available_dates(log: Callable[[str], None] = print) -> list[date]:
    """拉取表格并返回全部发货日期（供 GUI 填充日期下拉）。"""
    env = load_env()
    cfg = load_config()
    token = feishu.get_token(env["FEISHU_APP_ID"], env["FEISHU_APP_SECRET"])
    values = feishu.read_sheet(token, env["SHEET_APP_TOKEN"], env["SHEET_RANGE"])
    rows = to_rows(values, cfg["columns"])
    return available_dates(rows)


def run(arg_date: str | None, dry_run: bool, list_dates: bool, log: Callable[[str], None] = print) -> int:
    env = load_env()
    cfg = load_config()

    token = feishu.get_token(env["FEISHU_APP_ID"], env["FEISHU_APP_SECRET"])
    values = feishu.read_sheet(token, env["SHEET_APP_TOKEN"], env["SHEET_RANGE"])
    rows = to_rows(values, cfg["columns"])
    log(f"已读取表格 {len(rows)} 行数据。")

    if list_dates:
        for d in available_dates(rows):
            log(d.isoformat())
        return 0

    target = _resolve_target(rows, arg_date)
    day_rows = select_date_rows(rows, target)
    posters, warnings = build_posters(day_rows, target, cfg, all_rows=rows)

    for w in warnings:
        log(f"[提示] {w}")

    if not posters:
        raise ValueError(f"{target} 没有可生成海报的数据。")

    if dry_run:
        _print_dry_run(posters, target, log)
        return 0

    out_cfg = cfg.get("output") or {}
    out_dir = PROJECT_ROOT / (out_cfg.get("dir") or "output")
    out_dir.mkdir(parents=True, exist_ok=True)
    width = int(out_cfg.get("width") or 750)
    scale = int(out_cfg.get("scale") or 2)

    for poster in posters:
        html_path = out_dir / (Path(poster.filename).stem + ".html")
        html_path.write_text(render_html(poster, cfg), encoding="utf-8")
        png_path = out_dir / poster.filename
        render_png(html_path, png_path, width, scale)
        log(f"已生成：{png_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="从飞书电子表格生成蔬菜份额配送海报")
    parser.add_argument("--date", help="发货日期 YYYY-MM-DD，默认取当天")
    parser.add_argument("--dry-run", action="store_true", help="只打印提取结果，不生成图片")
    parser.add_argument("--list-dates", action="store_true", help="列出表格里的全部发货日期")
    args = parser.parse_args(argv)

    try:
        return run(args.date, args.dry_run, args.list_dates)
    except (ConfigError, feishu.FeishuError, ValueError) as exc:
        print(f"\n[错误] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
