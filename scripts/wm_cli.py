# -*- coding: utf-8 -*-
"""命令行入口：批量给 PDF / 图片加保密水印

用法示例：
  python wm_cli.py "D:/资料" --text "仅供XX使用" --opacity 0.16
  python wm_cli.py a.pdf b.pdf --text "机密" --out "D:/输出" --angle 40
"""
import argparse
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wm_core


def main():
    ap = argparse.ArgumentParser(description="PDF/图片批量水印（本地处理）")
    ap.add_argument("input", nargs="+", help="PDF/图片文件或目录")
    ap.add_argument("--text", required=True, help="水印文字（整句，不改字）")
    ap.add_argument("--out", default=None, help="输出目录（默认 输入目录/已加水印_日期）")
    ap.add_argument("--angle", type=float, default=40.0, help="倾斜角度，默认 40")
    ap.add_argument("--opacity", type=float, default=0.16, help="透明度 0.10-0.26，默认 0.16")
    ap.add_argument("--color", default="#666666", help="颜色，默认 #666666")
    ap.add_argument("--size", type=float, default=18.0, help="A4 基准字号，默认 18")
    ap.add_argument("--gap", type=float, default=9.4, help="带间距系数（字号倍数），默认 9.4≈6cm")
    ap.add_argument("--suffix", default="_已加水印", help="输出文件名后缀")
    ap.add_argument("--no-recursive", action="store_true", help="不递归子目录")
    a = ap.parse_args()

    tag = "_" + datetime.date.today().strftime("%Y%m%d")
    opt = wm_core.WatermarkOptions(a.text, angle=a.angle, color=a.color,
                                   opacity=a.opacity, font_size_a4=a.size,
                                   v_gap=a.gap, suffix=a.suffix)

    paths = []
    for t in a.input:
        paths += wm_core.collect(t, recursive=not a.no_recursive)
    if not paths:
        print("没有找到可处理的文件")
        return 2

    out = a.out or os.path.join(os.path.dirname(os.path.abspath(paths[0])), "已加水印" + tag)
    print(f"共 {len(paths)} 个文件 → {out}")
    res = wm_core.run(paths, out, opt, stamp_tag=tag, on_log=print)
    ok = sum(1 for r in res if r.get("dst"))
    print(f"完成 {ok}/{len(res)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
