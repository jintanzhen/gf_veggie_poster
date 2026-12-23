# 蔬菜份额配送海报生成器（新菜单衢州仓 / 新菜单珠海仓）

每天运行一次，从飞书电子表格「实际配送菜品仅套餐」读取当天数据，按「新菜单衢州仓」「新菜单珠海仓」两个工作表的版式生成两张配送海报 PNG，保存在 `output/`（同时保留同名 `.html` 便于核对）。

有两种使用方式：

- **方式 A：桌面版**（推荐，双击 exe，无需装 Python / 浏览器）——分发给同事用。
- **方式 B：源码版**（命令行或图形界面，开发 / 自己跑脚本用）。

---

## 使用方式 A：桌面版（打包好的 exe）

### 直接使用

拿到打包好的 `veggie_poster_gui` 文件夹后，双击其中的 `veggie_poster_gui.exe` 即可：

1. 启动后自动读取发货日期，并在下拉框里列出全部日期，默认选中今天（或最近的未来日期）。
2. 点「生成海报」即生成所选日期的海报到 `output/`。
3. 点「打开输出目录」可直接打开 `output/` 查看成品。

界面底部日志会显示读取、生成过程和错误信息。

### 打包（重新构建桌面版）

在开发机上执行（需要已装好下面的「源码版」环境）：

```powershell
uv pip install pyinstaller --python .venv/Scripts/python.exe   # 仅打包时需要，一次性
```

然后双击 `build.bat`，或在命令行执行同样的步骤。产物为：

```
dist/veggie_poster_gui/
├── veggie_poster_gui.exe        # 主程序（绿色版，双击运行）
├── _internal/                   # 程序与内嵌资源（模板、样式、依赖）
├── assets/                      # 品牌图片（山丘、Logo）
├── config.yaml                  # 版式配置（可编辑）
├── .env                         # 飞书凭据（预填，可编辑）
└── ms-playwright/               # 内置无头浏览器（约 324MB，免安装）
```

压缩 `veggie_poster_gui` 整个文件夹即可分发，同事解压即用。

> 说明：
> - 桌面版只内置了 Chromium 无头版（headless shell），体积约 324MB；已实测渲染效果与完整版一致。
> - `.env` 里含飞书 `app_secret`，随包分发相当于共享凭据，有泄露风险。若要收紧，删除 `build.bat` 中的 `copy /Y .env` 一行，让同事各自填写自己的凭据。

---

## 使用方式 B：源码版

### 首次安装

```powershell
cd e:/code/veggie_poster
uv venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -r pyproject.toml
.venv/Scripts/python.exe -m playwright install chromium
```

### 图形界面运行

```powershell
.venv\Scripts\python.exe -X utf8 -m veggie_poster.gui
```

打开一个 Tkinter 窗口，与桌面版功能一致（选日期 → 生成海报 → 打开输出目录）。

### 命令行运行

双击 `run.bat`，或执行：

```powershell
.venv\Scripts\python.exe -X utf8 -m veggie_poster.main                    # 生成今天发货的海报
.venv\Scripts\python.exe -X utf8 -m veggie_poster.main --date 2026-12-21  # 指定发货日期
.venv\Scripts\python.exe -X utf8 -m veggie_poster.main --dry-run          # 只查看提取结果，不出图
.venv\Scripts\python.exe -X utf8 -m veggie_poster.main --list-dates       # 列出表格里的发货日期
```

输出文件名形如 `20261222_新菜单衢州仓.png`。

---

## 配置说明

- `.env`：飞书应用凭证与表格位置。不要提交到版本库。
- `config.yaml`：
  - `columns`：飞书表格列名与内部字段的对应关系。
  - `packages`：套餐编码对应的海报标题和「每周配送N次」小字。
  - `gift_max_weight`：重量不超过该值（斤）的菜品视为赠送，名称后加「（赠送）」。
  - `note`：每段末尾的说明文字，留空则不显示。
  - `base_names`：发货基地 → 海报显示名称（如「衢州基地」→「衢州仓」）。
  - `output`：输出目录、画布宽度与缩放倍数。
  - `posters`：每张图的段落与套餐排布：
    - `sections`：图片里纵向排列的段落（每段一个 `base` + `type`）。
    - `layout`：每个小列表是一行，写 1 个编码为单列，写 2 个为双列；当天没有数据的套餐会自动跳过。
    - `arrive` / `day_offsets`：相对发货日期的天数，用于生成「周二 12-22 预计送达」文案。
    - `title` / `title_en`：段落标题与标题下的小字（英文）。
    - `titles`：可按套餐编码覆盖海报标题（如衢州仓的 `9A`）。
    - `hero_bg`：该海报头部（及底部）的背景色，不写则用默认深绿；例如珠海仓为 `#5fa430`。
    - `date_mode: next`：「生态瓜豆根茎份额配送清单」段落取主日期当天或之后最近一个有呱呱份额数据的日期。
  - `assets`：品牌图片路径。图片来自飞书表格「新菜单」工作表，可用 `scripts/fetch_assets.py` 重新下载。

---

## 辅助脚本

- `scripts/inspect_sheets.py`：列出电子表格的全部工作表，或打印某个工作表的内容。
- `scripts/dump_sheet.py`：打印数据表的表头、套餐编码和发货日期。
- `scripts/fetch_assets.py`：下载品牌图片到 `assets/`，并生成去字版山丘 `banner_hills.png`。

---

## 常见提示

- `表格里没有今天的数据`：表格尚未更新当天数据，用 `--list-dates` 查看后以 `--date` 指定。
- `没有 xx 的数据，已跳过`：当天该套餐未排菜品，属正常情况。
- `没有「生态瓜豆根茎份额配送清单」的套餐数据，段落已跳过`：该基地在数据表中没有近期的呱呱份额记录。
- `表格里有数据但未排版到海报的套餐`：该套餐当天有数据，但 `config.yaml` 的 `layout` 没写它，需要补上。
- `第 N 行重量不是数字，已跳过`：表格该行填错了，请通知维护人员修正。
