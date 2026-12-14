# PDF 批量水印工具

给 PDF / 扫描件 / 证照图片批量添加**半透明斜向保密水印**，纯本地处理，不上传任何外部服务。

适用于尽调材料、投标文件、融资 BP 等对外发送前的定级与留痕。

## 下载

| 平台 | 地址 |
|---|---|
| GitHub Releases | https://github.com/jiangabcyu4/pdf-watermark-batch/releases |
| Gitee Releases | https://gitee.com/jaeyeon/pdf-watermark-batch/releases |

- `PDFWatermark-v1.0.0-onefile-win64.exe`（31 MB）：单文件，双击即用
- `PDFWatermark-v1.0.0-portable-win64.zip`（30 MB）：解压即用，启动更快

## 特性

- **不改原件**：在副本上叠加文本水印，页数、页面尺寸、正文、批注、印章均不变
- **不重叠、不截断**：按垂直于文字方向分带排布，每条水印四角都在页面内，整句完整
- **不膨胀**：保存前做字体子集化，输出体积与原件同量级（2MB 原件 → 约 2MB）
- **批量**：整目录递归处理，保持子目录结构；图片按文件夹合并为一个 PDF
- **安全**：加密文件、带数字签名的文件自动跳过并报告，不破解、不移除签名
- **离线**：无任何网络请求

## 三种用法

### 1. 单文件版（最简单）

下载 `PDF批量水印.exe`，双击运行 → 添加文件/文件夹 → 填水印文字 → 开始。

### 2. 便携版（启动快）

下载 `PDF批量水印_v1.0.0_便携版.zip`，解压到任意目录，双击其中的 `PDF批量水印.exe`。
不写注册表、不装依赖，放 U 盘可直接用。

### 3. 命令行 / 脚本

```bash
# 整个目录（含子目录）
python scripts/wm_cli.py "D:/材料" --text "仅供XX使用，未经许可不得复制、转发或披露"

# 指定多份文件、自定义透明度与角度
python scripts/wm_cli.py a.pdf b.pdf --text "机密" --opacity 0.20 --angle 40

# 倒向水印（原样式旋转 180°）
python scripts/wm_cli.py "D:/材料" --text "机密" --angle 220
```

作为库调用：

```python
import wm_core
opt = wm_core.WatermarkOptions("仅供XX使用，未经许可不得复制、转发或披露", opacity=0.16)
wm_core.run(wm_core.collect("D:/材料"), "D:/输出", opt, stamp_tag="_20261214")
```

## 参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `text` | 必填 | 水印整句；A4 18pt 时约 31 字是单行上限 |
| `angle` | 40 | 斜向角度，正值向右上扬起；220 = 旋转 180° 倒向 |
| `color` | `#666666` | 灰色系，`#808080` 更淡 |
| `opacity` | 0.16 | 0.10–0.16 常规；扫描件可到 0.20；>0.25 会压正文 |
| `font_size_a4` | 18 | A4 基准字号，其他尺寸按短边等比缩放（14–26pt） |
| `v_gap` | 9.4 | 带间距 = 字号 × 系数（18pt ≈ 6cm），越小越密 |
| `suffix` | `_已加水印` | 输出文件名后缀 |

## 输出规则

- 目录：默认 `输入目录/已加水印_YYYYMMDD/`，保持原有子目录结构
- 命名：`原文件名_已加水印_YYYYMMDD.pdf`
- 图片：同一文件夹内的多张图片合并为 1 个 PDF（如证件正反面）
- 原文件：只读不改

## 实现要点（踩过的坑）

1. **水印重叠**：不能按屏幕 y 行距 + 水平错位排布。40° 斜向时水平位移几乎沿文字方向，垂直间距会被压到 7pt，文字必然叠压。必须按垂直于文字方向的 v 坐标分带。
2. **文件膨胀 7 倍**：直接 `insert_text` 会把整份中文字体（微软雅黑 18.8MB）嵌进每份输出。保存前必须 `subset_fonts()`。
3. **文字被边缘截断**：长句斜放后包围盒接近整页，位置稍偏就出界。所有实例必须做四角在页内检测。

## 体积说明

| 产物 | 体积 | 说明 |
|---|---|---|
| 单文件版 exe | 约 31 MB | 双击即用，冷启动约 1–2 秒（需解压到临时目录） |
| 便携版 zip | 约 30 MB | 解压后约 68 MB，启动 <1 秒 |
| 源码 | <100 KB | 需自行安装 `pymupdf` |

PDF 引擎（MuPDF）本身约 37 MB，这部分无法压缩。

## 从源码构建

```bash
pip install pymupdf pyinstaller
cd app
python -m PyInstaller --noconfirm build_onefile.spec   # 单文件版
python -m PyInstaller --noconfirm build_onedir.spec    # 便携版
```

构建脚本已剔除 PyMuPDF 2.x 附带的 ONNX 版面分析模型（约 51 MB）与开发头文件，只保留加水印所需的核心引擎。

## 许可

MIT
