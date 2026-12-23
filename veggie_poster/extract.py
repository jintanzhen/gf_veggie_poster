"""把表格行转换成海报数据模型。"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

WEEKDAYS = "一二三四五六日"


@dataclass
class Item:
    name: str
    weight: float
    gift: bool = False


@dataclass
class Package:
    code: str
    title: str
    subtitle: str
    items: list[Item] = field(default_factory=list)
    total: float = 0.0


@dataclass
class PosterSection:
    title: str
    title_en: str
    shipping_point: str
    delivery_time: str
    arrive_rows: list[tuple[str, str, str]]  # (标签, 星期文案, 日期文案)
    rows: list[list[Package]]
    note: str
    hero_bg: str = ""  # 头部背景色，留空用默认深绿


@dataclass
class Poster:
    name: str
    filename: str
    sections: list[PosterSection]
    hero_bg: str = ""  # 海报头部背景色，同时用于底部


@dataclass
class SheetRow:
    row_no: int      # 表格中的行号，便于提示
    base: str
    date: str
    weekday: str
    type: str
    package: str
    dish: str
    weight: str


def fmt_weight(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def parse_date(text: str) -> date | None:
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def locate_header(values: list[list[str]], columns: dict) -> tuple[int, dict[str, int]]:
    """在前 20 行内找到包含全部列名的表头行，返回 (行号, 列名->下标)。"""
    wanted = set(columns.values())
    for idx, row in enumerate(values[:20]):
        if wanted <= {c.strip() for c in row}:
            return idx, {key: row.index(name) for key, name in columns.items()}
    raise ValueError("表格前 20 行内找不到完整表头，请检查 config.yaml 的 columns 是否与表格列名一致。")


def to_rows(values: list[list[str]], columns: dict) -> list[SheetRow]:
    header_idx, col = locate_header(values, columns)
    rows: list[SheetRow] = []
    for offset, raw in enumerate(values[header_idx + 1 :], start=header_idx + 2):
        def cell(key: str) -> str:
            i = col[key]
            return raw[i] if i < len(raw) else ""

        if not cell("base") or not cell("dish"):
            continue
        rows.append(
            SheetRow(
                row_no=offset,
                base=cell("base"),
                date=cell("date"),
                weekday=cell("weekday"),
                type=cell("type"),
                package=cell("package"),
                dish=cell("dish"),
                weight=cell("weight"),
            )
        )
    return rows


def available_dates(rows: list[SheetRow]) -> list[date]:
    return sorted({d for r in rows if (d := parse_date(r.date))})


def select_date_rows(rows: list[SheetRow], target: date) -> list[SheetRow]:
    return [r for r in rows if parse_date(r.date) == target]


def _md(d: date) -> str:
    return f"{d.month:02d}-{d.day:02d}"


def _arrival_text(ship: date, offsets: list[int]) -> tuple[str, str]:
    """返回 (星期文案, 日期文案)，如 ('周二', '12-22') 或 ('周二 — 周三', '12-22 — 12-23')。"""
    start = ship + timedelta(days=int(offsets[0]))
    end = ship + timedelta(days=int(offsets[1]))
    if start == end:
        return f"周{WEEKDAYS[start.weekday()]}", _md(start)
    return (
        f"周{WEEKDAYS[start.weekday()]} — 周{WEEKDAYS[end.weekday()]}",
        f"{_md(start)} — {_md(end)}",
    )


def _build_package(code: str, title: str, subtitle: str, rows: list[SheetRow], gift_max: float, warnings: list[str]) -> Package:
    pkg = Package(code=code, title=title, subtitle=subtitle)
    seen: set[str] = set()
    for r in rows:
        try:
            weight = float(r.weight)
        except ValueError:
            if r.dish or r.weight:
                warnings.append(f"第 {r.row_no} 行重量「{r.weight}」不是数字，已跳过（{code} {r.dish}）")
            continue
        key = f"{r.dish}|{weight}"
        if key in seen:
            continue
        seen.add(key)
        gift = weight <= gift_max
        pkg.items.append(Item(name=r.dish, weight=weight, gift=gift))
        pkg.total += weight
    return pkg


def _section_matches(sec: dict, r: SheetRow) -> bool:
    return (
        r.base == sec["base"]
        and r.type == sec["type"]
        and (not sec.get("packages") or r.package in sec["packages"])
    )


def _section_date(sec: dict, all_rows: list[SheetRow], target: date) -> date | None:
    """段落使用的发货日期。"""
    if sec.get("date_mode") != "next":
        return target
    matched = [r for r in all_rows if _section_matches(sec, r)]
    dates = [d for d in available_dates(matched) if d >= target]
    return dates[0] if dates else None


def build_posters(
    day_rows: list[SheetRow], target: date, cfg: dict, all_rows: list[SheetRow] | None = None
) -> tuple[list[Poster], list[str]]:
    warnings: list[str] = []
    packages_cfg: dict[str, dict] = cfg["packages"]
    base_names: dict[str, str] = cfg.get("base_names") or {}
    gift_max = float(cfg.get("gift_max_weight") or 0)
    note = (cfg.get("note") or "").strip()
    all_rows = all_rows if all_rows is not None else day_rows
    posters: list[Poster] = []

    for poster_cfg in cfg["posters"]:
        sections: list[PosterSection] = []
        for sec in poster_cfg.get("sections") or []:
            name = poster_cfg["name"]
            sec_date = _section_date(sec, all_rows, target)
            if sec_date is None:
                warnings.append(f"「{name}」：{target} 及之后没有「{sec['title']}」的套餐数据，段落已跳过")
                continue
            sec_rows = [r for r in all_rows if parse_date(r.date) == sec_date and _section_matches(sec, r)]

            layout_rows: list[list[Package]] = []
            for row_codes in sec["layout"]:
                pkgs = []
                for code in row_codes:
                    code_rows = [r for r in sec_rows if r.package == code]
                    if not code_rows:
                        warnings.append(f"「{name}」：{sec_date} 没有 {code} 的数据，已跳过")
                        continue
                    pkg_cfg = packages_cfg[code]
                    title = (sec.get("titles") or {}).get(code) or pkg_cfg["title"]
                    pkgs.append(_build_package(code, title, pkg_cfg.get("subtitle") or "", code_rows, gift_max, warnings))
                if pkgs:
                    layout_rows.append(pkgs)

            used = {p.code for rws in layout_rows for p in rws}
            unused = sorted({r.package for r in sec_rows if r.package not in used})
            if unused:
                names = "、".join(packages_cfg.get(u, {}).get("title", u) if u in packages_cfg else u for u in unused)
                warnings.append(f"「{name}」：{sec_date} 表格里有数据但未排版到海报的套餐：{names}")

            arrive_rows = [
                (a["label"], *_arrival_text(sec_date, a["day_offsets"]))
                for a in sec.get("arrive") or []
            ]
            sections.append(
                PosterSection(
                    title=sec.get("title") or "",
                    title_en=sec.get("title_en") or "",
                    shipping_point=base_names.get(sec["base"], sec["base"]),
                    delivery_time=f"周{WEEKDAYS[sec_date.weekday()]}",
                    arrive_rows=arrive_rows,
                    rows=layout_rows,
                    note=note,
                    hero_bg=(poster_cfg.get("hero_bg") or "").strip(),
                )
            )
        if sections:
            posters.append(
                Poster(
                    name=poster_cfg["name"],
                    filename=poster_cfg["filename"].format(date=target.strftime("%Y%m%d")),
                    sections=sections,
                    hero_bg=(poster_cfg.get("hero_bg") or "").strip(),
                )
            )
    return posters, warnings
