"""PDF 盖章 / 电子签章工具

把印章图片或签名图片盖到 PDF:
  stamp —— 单页/多页盖章(签名同理), 支持位置预设、大小、透明度、旋转
  qfz   —— 骑缝章: 印章自动切条分布到每页右缘, 拼起是完整一章

运行: python pdf_seal.py --help
"""
import argparse
import io
import math
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui
from seal_lib import resolve_seal

DEP_HINT = "请先运行: python -m pip install pymupdf"
POS_PRESETS = {
    "rb": "右下", "lb": "左下", "rt": "右上", "lt": "左上", "c": "居中",
}


def ensure_fitz():
    try:
        import pymupdf
        return pymupdf
    except ImportError:
        try:
            import fitz
            return fitz
        except ImportError:
            ui.fail_exit("缺少依赖 pymupdf", DEP_HINT)


def open_pdf(fitz, path):
    p = Path(path)
    if not p.exists():
        ui.fail_exit(f"文件不存在: {p}", "请检查路径后重试")
    if p.suffix.lower() != ".pdf":
        ui.fail_exit(f"不是 PDF 文件: {p.name}", "本工具只处理 .pdf 文件")
    try:
        return fitz.open(str(p))
    except Exception as ex:
        ui.fail_exit(f"无法读取 PDF: {p.name}", str(ex))


def load_seal_image(seal_ref, opacity=100, rotate=0):
    """解析印章引用(库名或路径) -> 调透明度 -> 旋转, 返回 PNG bytes 及宽高"""
    p = resolve_seal(seal_ref)
    try:
        from PIL import Image
        img = Image.open(p).convert("RGBA")
    except Exception as ex:
        ui.fail_exit(f"无法读取印章图片: {p.name}", str(ex))
    if opacity < 100:
        a = img.getchannel("A").point(lambda v: int(v * opacity / 100))
        img.putalpha(a)
    if rotate:
        img = img.rotate(rotate, expand=True, resample=Image.BICUBIC)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), img.width, img.height


def parse_pages(spec, total):
    """页码: all / last / 1 / 1-3,5 -> 0-based 列表"""
    spec = (spec or "last").strip().lower()
    if spec == "all":
        return list(range(total))
    if spec == "last":
        return [total - 1]
    pages = set()
    try:
        for part in spec.split(","):
            part = part.strip()
            if "-" in part:
                s, e = part.split("-", 1)
                pages.update(range(int(s) - 1, int(e)))
            else:
                pages.add(int(part) - 1)
    except ValueError:
        ui.fail_exit(f"页码格式不正确: {spec!r}", "正确示例: all / last / 3 / 1-3,5")
    bad = [p + 1 for p in pages if p < 0 or p >= total]
    if bad:
        ui.fail_exit(f"页码超出范围: {bad}", f"文档共 {total} 页")
    return sorted(pages)


def seal_rect(page, img_w, img_h, pos, xy, scale_pct):
    """计算印章在页面上的摆放矩形(按宽度百分比缩放)"""
    import pymupdf
    pw, ph = page.rect.width, page.rect.height
    disp_w = pw * scale_pct / 100.0
    disp_h = disp_w * img_h / img_w
    margin = pw * 0.05
    if xy:
        x, y = xy
        x0, y0 = x, y
    else:
        m = {
            "rb": (pw - disp_w - margin, ph - disp_h - margin * 1.6),
            "lb": (margin, ph - disp_h - margin * 1.6),
            "rt": (pw - disp_w - margin, margin),
            "lt": (margin, margin),
            "c": ((pw - disp_w) / 2, (ph - disp_h) / 2),
        }[pos]
        x0, y0 = m
    return pymupdf.Rect(x0, y0, x0 + disp_w, y0 + disp_h)


def cmd_stamp(a, fitz):
    doc = open_pdf(fitz, a.infile)
    png, iw, ih = load_seal_image(a.seal, a.opacity, a.rotate)
    xy = None
    if a.xy:
        try:
            xs, ys = a.xy.split(",")
            xy = (float(xs), float(ys))
        except ValueError:
            ui.fail_exit(f"坐标格式不正确: {a.xy!r}", "正确示例: 400,600 (点, 页面左上为原点)")
    targets = parse_pages(a.page, doc.page_count)
    bar = ui.Bar(len(targets), label="盖章中")
    done = 0
    for i in targets:
        page = doc[i]
        rect = seal_rect(page, iw, ih, a.pos, xy, a.scale)
        page.insert_image(rect, stream=png, overlay=True)
        done += 1
        bar.update(done)
    bar.close()
    out = Path(a.out) if a.out else Path(a.infile).with_stem(Path(a.infile).stem + "_盖章")
    doc.save(str(out))
    pages_txt = a.page or "last"
    print()
    ui.ok(f"完成: {ui.cyan(str(out))}")
    print(f"  {ui.grey(f'共盖 {done} 页({pages_txt}) · 印章 {a.seal} · 位置 {POS_PRESETS.get(a.pos, a.pos)} · 透明度 {a.opacity}%')}")


def cmd_qfz(a, fitz):
    """骑缝章: 印章切 N 条竖条, 每页右缘贴一条"""
    from PIL import Image
    doc = open_pdf(fitz, a.infile)
    n = doc.page_count
    if n < 2:
        ui.fail_exit("文档只有 1 页", "骑缝章需 2 页以上, 单页请用 stamp")
    p = resolve_seal(a.seal)
    seal = Image.open(p).convert("RGBA")
    if a.opacity < 100:
        alpha = seal.getchannel("A").point(lambda v: int(v * a.opacity / 100))
        seal.putalpha(alpha)
    sw, sh = seal.size
    # 首尾页各显示半章宽的过渡: 简化为均分 N 条
    strip_w = sw / n
    pw_ph = []
    for i in range(n):
        r = doc[i].rect
        pw_ph.append((r.width, r.height))
    # 整章显示宽度 = 第一页宽的 scale%
    disp_total_w = pw_ph[0][0] * a.scale / 100.0
    disp_strip_w = disp_total_w / n
    disp_h_per_w = sh / sw
    bar = ui.Bar(n, label="骑缝章切条")
    for i in range(n):
        page = doc[i]
        ph = page.rect.height
        # 切条(首尾条保留完整 alpha)
        box = (int(i * strip_w), 0, int((i + 1) * strip_w), sh)
        strip = seal.crop(box)
        buf = io.BytesIO()
        strip.save(buf, format="PNG")
        disp_strip_h = disp_strip_w * (strip.height / strip.width)
        y = (ph - disp_strip_h) / 2 if a.center else ph - disp_strip_h - ph * 0.06
        rect = fitz.Rect(page.rect.width - disp_strip_w, y,
                         page.rect.width, y + disp_strip_h)
        page.insert_image(rect, stream=buf.getvalue(), overlay=True)
        bar.update(i + 1)
    bar.close()
    out = Path(a.out) if a.out else Path(a.infile).with_stem(Path(a.infile).stem + "_骑缝章")
    doc.save(str(out))
    print()
    ui.ok(f"骑缝章完成: {ui.cyan(str(out))}")
    print(f"  {ui.grey(f'共 {n} 页 · 印章已均分为 {n} 条竖贴右缘')}")


def main():
    ap = argparse.ArgumentParser(
        description="PDF 盖章 / 电子签章工具 —— 印章图片、手写签名盖到 PDF, 支持骑缝章",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python seal_lib.py add 公司公章 印章扫描.jpg      # 第一次: 章入库(自动去白底)\n"
               "  python seal_lib.py add 我的签名 签名扫描.jpg --type sign\n"
               "  python pdf_seal.py stamp 合同.pdf --seal 公司公章  # 之后按名字直接盖\n"
               "  python pdf_seal.py stamp 合同.pdf --seal 我的签名 --page all --pos rb --scale 18\n"
               "  python pdf_seal.py qfz 合同.pdf --seal 公司公章   # 骑缝章",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("stamp", help="盖章/签名到指定页")
    p1.add_argument("infile", help="PDF 文件")
    p1.add_argument("--seal", required=True, help="印章/签名: 库名(见 seal_lib.py list)或图片路径")
    p1.add_argument("--page", default="last", help="页码: last / all / 3 / 1-3,5 (默认 last)")
    p1.add_argument("--pos", default="rb", choices=list(POS_PRESETS), help="位置预设(默认 rb 右下)")
    p1.add_argument("--xy", default="", help="自定义坐标 x,y (点, 覆盖 --pos)")
    p1.add_argument("--scale", type=float, default=25.0, help="印章显示宽度占页宽百分比(默认 25)")
    p1.add_argument("--opacity", type=int, default=100, help="不透明度 0-100(默认 100)")
    p1.add_argument("--rotate", type=float, default=0, help="旋转角度(度, 逆时针)")
    p1.add_argument("--out", default="", help="输出路径(默认 原名_盖章.pdf)")

    p2 = sub.add_parser("qfz", help="骑缝章(切条分布到每页右缘)")
    p2.add_argument("infile", help="PDF 文件")
    p2.add_argument("--seal", required=True, help="印章: 库名(见 seal_lib.py list)或图片路径")
    p2.add_argument("--scale", type=float, default=20.0, help="整章显示宽度占页宽百分比(默认 20)")
    p2.add_argument("--opacity", type=int, default=100, help="不透明度 0-100")
    p2.add_argument("--center", action="store_true", help="垂直居中(默认贴右下)")
    p2.add_argument("--out", default="", help="输出路径(默认 原名_骑缝章.pdf)")

    a = ap.parse_args()
    fitz = ensure_fitz()
    title = "PDF 盖章签名" if a.cmd == "stamp" else "PDF 骑缝章"
    ui.banner(title, Path(a.infile).name)
    if a.cmd == "stamp":
        cmd_stamp(a, fitz)
    else:
        cmd_qfz(a, fitz)


if __name__ == "__main__":
    main()
