"""电子公章生成器

生成圆形/椭圆形电子印章图片(透明底 PNG), 供 pdf_seal.py 盖章使用。
绘制要素: 外环线、公司名沿弧环绕、中心五角星(可选)、下方章类型文字、编号。

运行: python seal_maker.py --help
注意: 生成图片仅供文档标记/示意用途, 不具备《电子签名法》法律效力。
"""
import argparse
import math
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui

RED = (214, 24, 37, 255)  # 公章红
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyhbd.ttc",   # 微软雅黑粗体
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]


def ensure_pil():
    try:
        from PIL import Image, ImageDraw, ImageFont  # noqa
        return True
    except ImportError:
        ui.fail_exit("缺少依赖 pillow", "请先运行: python -m pip install pillow")


def load_font(size, bold=True):
    from PIL import ImageFont
    paths = ([FONT_CANDIDATES[0]] if bold else []) + FONT_CANDIDATES
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    ui.fail_exit("找不到中文字体", "请确认 Windows 字体目录存在 msyh/simhei 字体")


def star_points(cx, cy, r_out, r_in, rot=-90):
    """五角星顶点(外内交替 10 点)"""
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def draw_arc_text(img, text, cx, cy, r, a_start, a_end, font, fill):
    """沿上弧逐字绘制: 字底朝圆心, 字顶朝外. a 单位为度(-180..0 为上半圈)"""
    from PIL import Image, ImageDraw
    n = len(text)
    if n == 0:
        return
    span_deg = a_end - a_start
    step = span_deg / max(n - 1, 1) if n > 1 else 0
    cell = font.size * 2          # 字符小画布(中心旋转, 不 expand)
    for i, ch in enumerate(text):
        a = math.radians(a_start + (step * i if n > 1 else span_deg / 2))
        glyph = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((cell / 2, cell / 2), ch, font=font, fill=fill, anchor="mm")
        # 旋转: 字顶始终背离圆心(角度 a=-90 即正上方时字正立)
        glyph = glyph.rotate(-(90 + math.degrees(a)), resample=Image.BICUBIC)
        px = cx + r * math.cos(a) - cell / 2
        py = cy + r * math.sin(a) - cell / 2
        img.alpha_composite(glyph, (int(px), int(py)))


def make_circle_seal(name, center_text, code, out, size=1000, star=True):
    from PIL import Image, ImageDraw
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    R = S * 0.46                      # 外环半径
    ring_w = max(int(S * 0.016), 4)   # 环线宽
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=RED, width=ring_w)
    # 公司名沿上弧(自适应字号防重叠): 字号 <= 弧长/字数 * 0.9
    R_text = R * 0.78
    span_deg = 130.0
    arc_len = R_text * math.radians(span_deg)
    fs = min(int(S * 0.085), max(int(arc_len / max(len(name), 1) * 0.9), 12))
    f_name = load_font(fs)
    a0 = -90 - span_deg / 2
    a1 = -90 + span_deg / 2
    draw_arc_text(img, name, cx, cy, R_text, a0, a1, f_name, RED)
    # 下方章类型(正读, 水平)
    f_mid = load_font(int(S * 0.115))
    d.text((cx, cy + R * 0.40), center_text, font=f_mid, fill=RED, anchor="mm")
    # 五角星
    if star:
        d.polygon(star_points(cx, cy - R * 0.04, S * 0.11, S * 0.045), fill=RED)
    # 编号(章外下方或环内底部)
    if code:
        f_code = load_font(int(S * 0.05), bold=False)
        d.text((cx, cy + R * 0.68), code, font=f_code, fill=RED, anchor="mm")
    img.save(out)
    return out


def make_oval_seal(name, center_text, code, out, size=1000, star=False):
    from PIL import Image, ImageDraw
    W, H = int(size * 1.35), size       # 椭圆章横向
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, H / 2
    RX, RY = W * 0.465, H * 0.455
    ring_w = max(int(size * 0.016), 4)
    d.ellipse([cx - RX, cy - RY, cx + RX, cy + RY], outline=RED, width=ring_w)
    # 公司名沿椭圆上弧(自适应字号防重叠)
    r_mid = 0.78 * (RX + RY) / 2
    span_deg = 145.0
    arc_len = r_mid * math.radians(span_deg)
    fs = min(int(size * 0.082), max(int(arc_len / max(len(name), 1) * 0.9), 12))
    f_name = load_font(fs)
    cell = f_name.size * 2
    n = len(name)
    for i, ch in enumerate(name):
        a = math.radians(-90 - span_deg / 2 + (span_deg / max(n - 1, 1)) * i) if n > 1 else math.radians(-90)
        px0, py0 = cx + RX * 0.78 * math.cos(a), cy + RY * 0.78 * math.sin(a)
        glyph = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((cell / 2, cell / 2), ch, font=f_name, fill=RED, anchor="mm")
        rot_deg = -(90 + math.degrees(a)) * 0.62   # 椭圆弧度柔和些
        glyph = glyph.rotate(rot_deg, resample=Image.BICUBIC)
        img.alpha_composite(glyph, (int(px0 - cell / 2), int(py0 - cell / 2)))
    if star:
        d.polygon(star_points(cx, cy - RY * 0.06, size * 0.10, size * 0.042), fill=RED)
    f_mid = load_font(int(size * 0.105))
    d.text((cx, cy + RY * 0.42), center_text, font=f_mid, fill=RED, anchor="mm")
    if code:
        f_code = load_font(int(size * 0.048), bold=False)
        d.text((cx, cy + RY * 0.70), code, font=f_code, fill=RED, anchor="mm")
    img.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(
        description="电子公章生成器 —— 生成透明底 PNG 印章图片(供盖章脚本使用)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python seal_maker.py circle --name 北京翠鸟智擎科技有限公司 --type 财务专用章 --code 1101011234567\n"
               "  python seal_maker.py oval --name 北京翠鸟智擎科技有限公司 --type 合同专用章 --no-star",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    for sc, default_type in (("circle", "财务专用章"), ("oval", "合同专用章")):
        p = sub.add_parser(sc)
        p.add_argument("--name", required=True, help="公司名(沿弧环绕)")
        p.add_argument("--type", dest="center_text", default=default_type,
                       help=f"章类型文字(默认 {default_type})")
        p.add_argument("--code", default="", help="印章编号(如防伪码), 留空不生成")
        p.add_argument("--no-star", dest="star", action="store_false", help="不画五角星")
        p.add_argument("--out", default="", help="输出 PNG 路径(默认 公章_<类型>.png)")
    a = ap.parse_args()
    ensure_pil()
    out = Path(a.out) if a.out else Path.cwd() / f"公章_{a.center_text}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    ui.banner("电子公章生成器", f"{'圆形' if a.cmd == 'circle' else '椭圆'}章 · {a.center_text}")
    ui.info("正在绘制...")
    if a.cmd == "circle":
        make_circle_seal(a.name, a.center_text, a.code, out, star=a.star)
    else:
        make_oval_seal(a.name, a.center_text, a.code, out, star=a.star)
    ui.ok(f"印章已生成: {ui.cyan(str(out))}")
    print(f"  {ui.grey('↳ 透明底 PNG, 可直接用 pdf_seal.py stamp 盖到 PDF')}")
    print(f"  {ui.yellow('⚠ 生成图片仅供文档标记/示意用途, 不具备电子签名法律效力')}")


if __name__ == "__main__":
    main()
