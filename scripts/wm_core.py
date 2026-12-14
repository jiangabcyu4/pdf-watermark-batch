# -*- coding: utf-8 -*-
"""PDF/图片批量保密水印核心模块（纯本地，无网络依赖）

设计要点
1. 水印是叠加在页面内容之上的文本对象，不改动原页面对象、不改页数/尺寸/正文；
2. 排布按“垂直于文字方向的 v 坐标”分带，带间距远大于字高 → 几何上不可能重叠；
3. 每个实例四角都必须落在页面内 → 整句完整显示，不被页面边缘截断；
4. 保存前做字体子集化，避免整份中文字体把文件撑大（18MB → 几十 KB）。
"""
from __future__ import annotations

import math
import os
import pymupdf

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
DEFAULT_FONT = "C:/Windows/Fonts/msyh.ttc"


class WatermarkOptions:
    def __init__(self, text, angle=40.0, color="#666666", opacity=0.16,
                 font_file=None, font_size_a4=18.0, v_gap=9.4, margin=10.0,
                 suffix="_已加水印", keep_original=True):
        self.text = text
        self.angle = float(angle)
        self.color = _hex_to_rgb(color)
        self.opacity = float(opacity)
        self.font_file = font_file or DEFAULT_FONT
        self.font_size_a4 = float(font_size_a4)
        self.v_gap = float(v_gap)      # 带间距 = 字号 × v_gap（≈6cm 于 18pt）
        self.margin = float(margin)
        self.suffix = suffix
        self.keep_original = keep_original


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class WatermarkError(Exception):
    pass


class _Stamper:
    def __init__(self, opt: WatermarkOptions):
        self.opt = opt
        self.font = pymupdf.Font(fontfile=opt.font_file)

    def font_size(self, rect):
        short = min(rect.width, rect.height)
        return max(14.0, min(26.0, round(self.opt.font_size_a4 * (short / 595.0))))

    def _bands(self, rect, fs):
        opt = self.opt
        W = self.font.text_length(opt.text, fs)
        H = fs * 1.32
        a = math.radians(opt.angle)
        ca, sa = math.cos(a), math.sin(a)
        d = pymupdf.Point(ca, -sa)
        n = pymupdf.Point(sa, ca)
        m = opt.margin
        inner = pymupdf.Rect(rect.x0 + m, rect.y0 + m, rect.x1 - m, rect.y1 - m)

        def band(anchor):
            return [anchor,
                    pymupdf.Point(anchor.x + W * d.x, anchor.y + W * d.y),
                    pymupdf.Point(anchor.x + W * d.x + H * n.x, anchor.y + W * d.y + H * n.y),
                    pymupdf.Point(anchor.x + H * n.x, anchor.y + H * n.y)]

        def fits(anchor):
            return all(inner.contains(p) for p in band(anchor))

        cs = [(rect.x0, rect.y0), (rect.x1, rect.y0), (rect.x1, rect.y1), (rect.x0, rect.y1)]
        vs = [x * sa + y * ca for x, y in cs]
        vmin, vmax = min(vs), max(vs)

        out = []
        idx = 0
        v = vmin
        step = max(fs * opt.v_gap, 120.0)
        while v + H <= vmax + 0.5:
            valid = []
            x = rect.x0
            while x <= rect.x1:
                y = (v - x * sa) / ca if ca else 0
                if fits(pymupdf.Point(x, y)):
                    valid.append(pymupdf.Point(x, y))
                x += 2.0
            if valid:
                out.append(valid[0] if idx % 2 == 0 else valid[-1])
            idx += 1
            v += step
        return out, W, H, d, n, fs

    def stamp(self, page):
        rect = page.rect
        fs = self.font_size(rect)
        bases, W, H, d, n, fs = self._bands(rect, fs)
        if not bases:                      # 页面过小：逐级缩小字号兜底
            f = fs
            while f >= 8 and not bases:
                f -= 1
                bases, W, H, d, n, fs = self._bands(rect, f)
        for anchor in bases:
            base = pymupdf.Point(anchor.x + H * 0.76 * n.x, anchor.y + H * 0.76 * n.y)
            page.insert_text(
                base, self.opt.text,
                fontname="WM", fontfile=self.opt.font_file, fontsize=fs,
                color=self.opt.color, fill_opacity=self.opt.opacity,
                morph=(base, pymupdf.Matrix(self.opt.angle)),
                overlay=True,
            )
        return len(bases), fs


def _guard(doc, path):
    if doc.needs_pass:
        raise WatermarkError(f"文件已加密，需要密码，未处理：{path}")
    try:
        if doc.get_sigflags() > 0:
            raise WatermarkError(f"文件带数字签名，按要求停止处理：{path}")
    except WatermarkError:
        raise
    except Exception:
        pass


def watermark_pdf(src, dst, opt: WatermarkOptions):
    st = _Stamper(opt)
    doc = pymupdf.open(src)
    _guard(doc, src)
    counts = []
    for page in doc:
        n, fs = st.stamp(page)
        counts.append(n)
    md = {k: v for k, v in doc.metadata.items()
          if k in ("title", "author", "subject", "keywords", "creator", "producer",
                   "creationDate", "modDate")}
    md["keywords"] = opt.text
    doc.set_metadata(md)
    doc.subset_fonts()
    doc.save(dst, garbage=3, deflate=True)
    pages = doc.page_count
    doc.close()
    return pages, counts


def images_to_pdf(img_paths, dst, opt: WatermarkOptions):
    st = _Stamper(opt)
    doc = pymupdf.open()
    for ip in img_paths:
        pix = pymupdf.Pixmap(ip)
        iw, ih = pix.width, pix.height
        pix = None
        pw, ph = 595.0, ih * (595.0 / iw)
        if ph > 841.0:
            pw, ph = iw * (841.0 / ih), 841.0
        page = doc.new_page(width=pw, height=ph)
        page.insert_image(page.rect, filename=ip, keep_proportion=True)
        st.stamp(page)
    doc.set_metadata({"keywords": opt.text, "creator": "pdf-watermark-batch"})
    doc.subset_fonts()
    doc.save(dst, garbage=3, deflate=True)
    n = doc.page_count
    doc.close()
    return n


def collect(target, recursive=True):
    """收集 PDF 与图片（目录递归）"""
    if os.path.isfile(target):
        return [target]
    out = []
    for dp, _, fn in os.walk(target):
        for f in sorted(fn):
            if f.lower().endswith(".pdf") or os.path.splitext(f)[1].lower() in IMG_EXT:
                out.append(os.path.join(dp, f))
        if not recursive:
            break
    return out


def run(paths, out_dir, opt: WatermarkOptions, stamp_tag="", on_log=None):
    """批量处理，返回结果列表。图片按所在目录合并为 1 个 PDF。"""
    log = on_log or (lambda s: None)
    results = []
    os.makedirs(out_dir, exist_ok=True)
    seen_img_dir = set()
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        base = os.path.splitext(os.path.basename(p))[0]
        dst = os.path.join(out_dir, f"{base}{opt.suffix}{stamp_tag}.pdf")
        try:
            if ext == ".pdf":
                pages, counts = watermark_pdf(p, dst, opt)
                results.append(dict(src=p, dst=dst, pages=pages, stamps=counts))
                log(f"OK  {os.path.basename(p)}  {pages}页  水印{sum(counts)}条")
            elif ext in IMG_EXT:
                folder = os.path.dirname(p)
                if folder in seen_img_dir:
                    continue
                seen_img_dir.add(folder)
                imgs = [q for q in paths
                        if os.path.dirname(q) == folder and os.path.splitext(q)[1].lower() in IMG_EXT]
                name = os.path.basename(folder) or "图片"
                dst = os.path.join(out_dir, f"{name}{opt.suffix}{stamp_tag}.pdf")
                n = images_to_pdf(imgs, dst, opt)
                results.append(dict(src=imgs, dst=dst, pages=n, stamps=[]))
                log(f"OK  {name}（{len(imgs)}张图片合并）  {n}页")
            else:
                continue
        except WatermarkError as e:
            log(f"跳过  {os.path.basename(p)}  {e}")
            results.append(dict(src=p, dst=None, error=str(e)))
        except Exception as e:
            log(f"失败  {os.path.basename(p)}  {type(e).__name__}: {e}")
            results.append(dict(src=p, dst=None, error=f"{type(e).__name__}: {e}"))
    return results
