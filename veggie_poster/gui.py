"""Tkinter 图形界面入口（打包后的双击入口）。"""
from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from datetime import date
from tkinter import ttk

from veggie_poster import main as poster_main
from veggie_poster.config import PROJECT_ROOT, load_config


class PosterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.log_queue: "queue.Queue[tuple]" = queue.Queue()
        self.dates: list[date] = []
        self.busy = False

        root.title("蔬菜份额配送海报生成器")
        root.geometry("680x560")
        root.minsize(560, 480)

        self._build_widgets()
        self._refresh_dates()

    # ---------- 界面 ----------
    def _build_widgets(self) -> None:
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")

        ttk.Label(top, text="发货日期：").pack(side="left")
        self.date_var = tk.StringVar()
        self.date_box = ttk.Combobox(top, textvariable=self.date_var, state="readonly", width=14)
        self.date_box.pack(side="left", padx=(0, 8))

        self.refresh_btn = ttk.Button(top, text="刷新日期", command=self._refresh_dates)
        self.refresh_btn.pack(side="left")

        btns = ttk.Frame(self.root, padding=(12, 0, 12, 6))
        btns.pack(fill="x")
        self.gen_btn = ttk.Button(btns, text="生成海报", command=self._generate)
        self.gen_btn.pack(side="left", padx=(0, 8))
        self.open_btn = ttk.Button(btns, text="打开输出目录", command=self._open_output)
        self.open_btn.pack(side="left")

        log_frame = ttk.Frame(self.root, padding=(12, 0, 12, 12))
        log_frame.pack(fill="both", expand=True)
        self.text = tk.Text(log_frame, state="disabled", wrap="word", font=("Microsoft YaHei", 10))
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)

        self._append("启动后自动读取发货日期；也可点「生成海报」直接生成今天（或所选日期）的海报。\n")

    # ---------- 日志 ----------
    def _queue_log(self, msg: str) -> None:
        self.log_queue.put(("log", msg))

    def _queue_done(self) -> None:
        self.log_queue.put(("done", None))

    def _append(self, text: str) -> None:
        self.text.configure(state="normal")
        self.text.insert("end", text)
        self.text.see("end")
        self.text.configure(state="disabled")

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self.log_queue.get_nowait()
                if kind == "log":
                    self._append(payload + "\n")
                elif kind == "dates":
                    self._set_dates(payload)
                elif kind == "done":
                    self.busy = False
                    self.gen_btn.configure(state="normal")
                    self.refresh_btn.configure(state="normal")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    # ---------- 动作 ----------
    def _refresh_dates(self) -> None:
        if self.busy:
            return
        self.busy = True
        self.gen_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self._append("正在读取表格日期…\n")
        threading.Thread(target=self._refresh_worker, daemon=True).start()

    def _refresh_worker(self) -> None:
        try:
            dates = poster_main.list_available_dates(log=self._queue_log)
            self.log_queue.put(("dates", dates))
        except Exception as exc:  # noqa: BLE001 - 界面兜底
            self._queue_log(f"[错误] {exc}")
        finally:
            self._queue_done()

    def _set_dates(self, dates: list[date]) -> None:
        self.dates = dates
        labels = [d.isoformat() for d in dates]
        self.date_box.configure(values=labels)
        if labels:
            today = date.today()
            pick = today if today in dates else next((d for d in dates if d >= today), dates[-1])
            self.date_var.set(pick.isoformat())
            self._append(f"共 {len(dates)} 个发货日期，默认选择 {pick.isoformat()}。\n")

    def _generate(self) -> None:
        if self.busy:
            return
        val = self.date_var.get().strip()
        self.busy = True
        self.gen_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self._append(f"开始生成 {val or '今天'} 的海报…\n")
        threading.Thread(target=self._generate_worker, args=(val,), daemon=True).start()

    def _generate_worker(self, val: str) -> None:
        try:
            poster_main.run(val or None, False, False, log=self._queue_log)
            self._queue_log("完成。")
        except Exception as exc:  # noqa: BLE001 - 界面兜底
            self._queue_log(f"[错误] {exc}")
        finally:
            self._queue_done()

    def _open_output(self) -> None:
        try:
            cfg = load_config()
            out_dir = PROJECT_ROOT / (cfg.get("output") or {}).get("dir", "output")
            out_dir.mkdir(parents=True, exist_ok=True)
            os.startfile(out_dir)  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001 - 界面兜底
            self._append(f"[错误] 无法打开输出目录：{exc}\n")


def main() -> None:
    root = tk.Tk()
    app = PosterApp(root)
    root.after(100, app._poll_queue)
    root.mainloop()


if __name__ == "__main__":
    main()
