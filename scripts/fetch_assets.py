"""工具：从飞书表格里下载海报用的品牌图片到 assets/。

用法：.venv\\Scripts\\python.exe -X utf8 scripts\\fetch_assets.py
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import requests
from PIL import Image, ImageChops, ImageFilter, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from veggie_poster import feishu  # noqa: E402
from veggie_poster.config import PROJECT_ROOT, load_env  # noqa: E402

# 图片来自工作表「新菜单衢州仓」「新菜单珠海仓」中嵌入的图片
IMAGES = {
    "banner_header.png": "Ick3bzIEjoYrgoxQOJLclgJYno1",
    "logo_footer.png": "IrwnbSRdZoA9JjxpjoRcKBe8nlc",
}


def make_clean_hills(src: Path, dst: Path) -> None:
    """把头部横幅里自带的白色品牌字去掉，只保留绿色山丘，供叠加 Logo 使用。

    压在山丘上的白字用山丘的绿色填补，落在透明背景上的白字改为透明。
    """
    img = Image.open(src).convert("RGBA")
    r, g, b, a = img.split()
    white = ImageChops.multiply(
        ImageChops.multiply(r.point(lambda v: 255 if v > 205 else 0), g.point(lambda v: 255 if v > 205 else 0)),
        ImageChops.multiply(b.point(lambda v: 255 if v > 205 else 0), a.point(lambda v: 255 if v > 0 else 0)),
    )
    green = ImageChops.multiply(
        g.point(lambda v: 255 if v > 140 else 0),
        ImageChops.multiply(r.point(lambda v: 255 if v < 170 else 0), b.point(lambda v: 255 if v < 130 else 0)),
    )
    near_green = green.filter(ImageFilter.MaxFilter(31))
    on_hills = ImageChops.multiply(white, near_green)
    off_hills = ImageChops.multiply(white, ImageChops.invert(near_green))

    avg = ImageStat.Stat(img.convert("RGB"), mask=green).mean
    hill_color = Image.new("RGBA", img.size, tuple(int(v) for v in avg) + (255,))
    result = Image.composite(hill_color, img, on_hills)
    result.putalpha(ImageChops.subtract(a, off_hills))
    result.save(dst)


def main() -> None:
    env = load_env()
    token = feishu.get_token(env["FEISHU_APP_ID"], env["FEISHU_APP_SECRET"])
    s = requests.Session()
    s.trust_env = False
    s.headers["Authorization"] = f"Bearer {token}"
    out_dir = PROJECT_ROOT / "assets"
    out_dir.mkdir(exist_ok=True)
    for name, file_token in IMAGES.items():
        resp = s.get(f"https://open.feishu.cn/open-apis/drive/v1/medias/{file_token}/download")
        if not resp.ok:
            print(f"下载失败 {name}：HTTP {resp.status_code} {resp.text[:200]}")
            continue
        # 接口返回的图片尾部可能带有多余数据，用 Pillow 重新保存为标准 PNG
        img = Image.open(io.BytesIO(resp.content))
        img.load()
        img.convert("RGBA").save(out_dir / name)
        print(f"已保存 {out_dir / name}（{img.size[0]}x{img.size[1]}）")

    make_clean_hills(out_dir / "banner_header.png", out_dir / "banner_hills.png")
    print(f"已生成 {out_dir / 'banner_hills.png'}（去掉白字的山丘横幅）")


if __name__ == "__main__":
    main()
