# -*- coding: utf-8 -*-
"""PDF 批量水印工具（本地 GUI）
批量导入 PDF/图片 → 输入水印文字 → 一键加半透明斜向水印
"""
import os
import sys
import queue
import threading
import datetime
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "scripts"))
import wm_core

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

DEFAULT_TEXT = "仅供华西银峰投资后尽职调查使用，未经书面许可不得复制、转发或披露"
FONT_CANDIDATES = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
                   "C:/Windows/Fonts/simsun.ttc"]


def pick_font():
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    return FONT_CANDIDATES[0]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PDF 批量水印工具（本地处理 · 不上传）")
        self.geometry("760x620")
        self.minsize(700, 560)
        self.files = []
        self.q = queue.Queue()
        self.worker = None
        self._build()
        self.after(120, self._drain)

    # ---------- UI ----------
    def _build(self):
        pad = dict(padx=8, pady=4)
        top = ttk.LabelFrame(self, text="1. 选择文件（PDF / 图片，图片同目录合并为一个 PDF）")
        top.pack(fill="both", expand=False, **pad)

        bar = ttk.Frame(top)
        bar.pack(fill="x", padx=6, pady=4)
        ttk.Button(bar, text="添加文件", command=self.add_files).pack(side="left")
        ttk.Button(bar, text="添加文件夹", command=self.add_folder).pack(side="left", padx=6)
        ttk.Button(bar, text="移除选中", command=self.remove_sel).pack(side="left")
        ttk.Button(bar, text="清空", command=self.clear).pack(side="left", padx=6)

        box = ttk.Frame(top)
        box.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.lb = tk.Listbox(box, height=6, selectmode="extended", activestyle="none")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.lb.yview)
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        mid = ttk.LabelFrame(self, text="2. 水印设置")
        mid.pack(fill="x", **pad)
        r1 = ttk.Frame(mid)
        r1.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Label(r1, text="水印文字：").pack(side="left")
        self.txt = ttk.Entry(r1)
        self.txt.pack(side="left", fill="x", expand=True)
        self.txt.insert(0, DEFAULT_TEXT)

        r2 = ttk.Frame(mid)
        r2.pack(fill="x", padx=6, pady=4)
        ttk.Label(r2, text="角度").pack(side="left")
        self.angle = ttk.Spinbox(r2, from_=-180, to=180, width=5)
        self.angle.set(40)
        self.angle.pack(side="left", padx=(2, 12))

        ttk.Label(r2, text="透明度").pack(side="left")
        self.opacity = ttk.Spinbox(r2, from_=0.05, to=0.60, increment=0.01, width=6)
        self.opacity.set(0.16)
        self.opacity.pack(side="left", padx=(2, 12))

        ttk.Label(r2, text="A4字号").pack(side="left")
        self.size = ttk.Spinbox(r2, from_=10, to=30, width=5)
        self.size.set(18)
        self.size.pack(side="left", padx=(2, 12))

        ttk.Label(r2, text="颜色").pack(side="left")
        self.color = ttk.Entry(r2, width=9)
        self.color.insert(0, "#666666")
        self.color.pack(side="left", padx=(2, 12))

        r3 = ttk.Frame(mid)
        r3.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Label(r3, text="输出目录：").pack(side="left")
        self.out = ttk.Entry(r3)
        self.out.pack(side="left", fill="x", expand=True)
        ttk.Button(r3, text="浏览", command=self.pick_out).pack(side="left", padx=4)
        ttk.Label(r3, text="（留空=原目录/已加水印_日期）", foreground="#888").pack(side="left")

        bot = ttk.Frame(self)
        bot.pack(fill="x", **pad)
        self.btn = ttk.Button(bot, text="开始加水印", command=self.start)
        self.btn.pack(side="left")
        self.pb = ttk.Progressbar(bot, mode="determinate")
        self.pb.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(bot, text="打开输出目录", command=self.open_out).pack(side="left")

        logf = ttk.LabelFrame(self, text="日志")
        logf.pack(fill="both", expand=True, **pad)
        self.logw = tk.Text(logf, height=10, wrap="word", state="disabled")
        lsb = ttk.Scrollbar(logf, orient="vertical", command=self.logw.yview)
        self.logw.configure(yscrollcommand=lsb.set)
        self.logw.pack(side="left", fill="both", expand=True)
        lsb.pack(side="right", fill="y")

    # ---------- actions ----------
    def add_files(self):
        fs = filedialog.askopenfilenames(
            title="选择文件",
            filetypes=[("PDF/图片", "*.pdf *.jpg *.jpeg *.png *.bmp *.tif *.tiff"),
                       ("所有文件", "*.*")])
        for f in fs:
            if f not in self.files:
                self.files.append(f)
                self.lb.insert("end", f)
        self._log(f"已添加 {len(fs)} 个文件")

    def add_folder(self):
        d = filedialog.askdirectory(title="选择文件夹（含子目录）")
        if not d:
            return
        found = wm_core.collect(d, recursive=True)
        n = 0
        for f in found:
            if f not in self.files:
                self.files.append(f)
                self.lb.insert("end", f)
                n += 1
        self._log(f"文件夹内发现 {len(found)} 个文件，新增 {n} 个")

    def remove_sel(self):
        for i in reversed(self.lb.curselection()):
            self.lb.delete(i)
            self.files.pop(i)

    def clear(self):
        self.files.clear()
        self.lb.delete(0, "end")

    def pick_out(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.out.delete(0, "end")
            self.out.insert(0, d)

    def open_out(self):
        d = self.out.get().strip()
        if not d:
            if not self.files:
                return
            d = os.path.join(os.path.dirname(self.files[0]),
                             "已加水印_" + datetime.date.today().strftime("%Y%m%d"))
        if os.path.isdir(d):
            os.startfile(d)
        else:
            messagebox.showinfo("提示", "输出目录还不存在")

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        text = self.txt.get().strip()
        if not text:
            messagebox.showwarning("缺少水印文字", "请先输入水印文字")
            return
        if not self.files:
            messagebox.showwarning("没有文件", "请先添加 PDF 或图片")
            return
        try:
            opt = wm_core.WatermarkOptions(
                text,
                angle=float(self.angle.get()),
                color=self.color.get().strip() or "#666666",
                opacity=float(self.opacity.get()),
                font_file=pick_font(),
                font_size_a4=float(self.size.get()),
            )
        except Exception as e:
            messagebox.showerror("参数错误", str(e))
            return

        out = self.out.get().strip()
        if not out:
            out = os.path.join(os.path.dirname(os.path.abspath(self.files[0])),
                               "已加水印_" + datetime.date.today().strftime("%Y%m%d"))
            self.out.delete(0, "end")
            self.out.insert(0, out)

        files = list(self.files)
        tag = "_" + datetime.date.today().strftime("%Y%m%d")
        self.btn.configure(state="disabled")
        self.pb.configure(maximum=len(files), value=0)
        self._log("=" * 52)
        self._log(f"开始处理 {len(files)} 个文件 → {out}")

        def job():
            try:
                res = wm_core.run(files, out, opt, stamp_tag=tag,
                                  on_log=lambda s: self.q.put(("log", s)))
                ok = sum(1 for r in res if r.get("dst"))
                self.q.put(("done", (ok, len(res), out)))
            except Exception:
                self.q.put(("err", traceback.format_exc()))

        self.worker = threading.Thread(target=job, daemon=True)
        self.worker.start()

    # ---------- helpers ----------
    def _log(self, s):
        self.logw.configure(state="normal")
        self.logw.insert("end", s + "\n")
        self.logw.see("end")
        self.logw.configure(state="disabled")

    def _drain(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log":
                    self._log(payload)
                    self.pb.step(1)
                elif kind == "done":
                    ok, total, out = payload
                    self.btn.configure(state="normal")
                    self._log(f"完成 {ok}/{total}")
                    messagebox.showinfo("完成", f"已处理 {ok}/{total} 个文件\n\n输出目录：\n{out}")
                elif kind == "err":
                    self.btn.configure(state="normal")
                    self._log(payload)
                    messagebox.showerror("出错", payload.splitlines()[-1])
        except queue.Empty:
            pass
        self.after(120, self._drain)


def selftest(pdf):
    opt = wm_core.WatermarkOptions(DEFAULT_TEXT, opacity=0.16)
    out = os.path.join(os.path.dirname(os.path.abspath(pdf)), "_selftest")
    os.makedirs(out, exist_ok=True)
    res = wm_core.run([pdf], out, opt, stamp_tag="_selftest", on_log=print)
    print("RESULT", res)
    return 0 if res and res[0].get("dst") else 1


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--selftest":
        sys.exit(selftest(sys.argv[2]))
    App().mainloop()
