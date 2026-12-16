"""印章库管理 —— 章图片/扫描件、手写签名统一入库, 盖章时直接按名字调用

库位置: ~/.lingluan_pdf_seal/ (用户目录, 所有 PDF 通用)
入库时自动: 白底转透明(扫描件/照片) -> 裁剪到内容区 -> 存为标准透明 PNG

运行: python seal_lib.py --help
子命令: add / list / remove
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui

LIB_DIR = Path.home() / ".lingluan_pdf_seal"
META = LIB_DIR / "library.json"


def ensure_pil():
    try:
        from PIL import Image  # noqa
        return True
    except ImportError:
        ui.fail_exit("缺少依赖 pillow", "请先运行: python -m pip install pillow")


def load_meta():
    if META.exists():
        try:
            return json.loads(META.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_meta(meta):
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def clean_white_bg(img, threshold=205, feather=1.2):
    """白底/浅底转透明 + 裁剪内容区. threshold: 亮度高于该值视为背景"""
    from PIL import Image, ImageFilter
    img = img.convert("RGBA")
    gray = img.convert("L")
    # alpha: 背景亮处 -> 0, 内容 -> 255, 中间过渡(羽化)
    alpha = gray.point(lambda v: 0 if v >= threshold else (255 if v < threshold - 30 else int((threshold - v) / 30 * 255)))
    if feather > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(feather))
    img.putalpha(alpha)
    bbox = alpha.getbbox()
    if bbox:
        pad = 6
        bbox = (max(bbox[0] - pad, 0), max(bbox[1] - pad, 0),
                min(bbox[2] + pad, img.width), min(bbox[3] + pad, img.height))
        img = img.crop(bbox)
    return img


def is_photo_like(img):
    """粗判是否扫描件/照片(四角为白/浅色) -> 建议去底"""
    from PIL import Image
    rgb = img.convert("RGB")
    w, h = rgb.size
    corners = [rgb.getpixel((x, y)) for x, y in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    return all(sum(c) / 3 > 200 for c in corners)


def resolve_seal(name_or_path):
    """--seal 参数解析: 先查印章库, 再按文件路径"""
    p = Path(name_or_path)
    if p.exists():
        return p
    cand = LIB_DIR / f"{name_or_path}.png"
    if cand.exists():
        return cand
    # 宽容: 用户没输扩展名 / 输了中文名带"章"
    meta = load_meta()
    if name_or_path in meta:
        f = LIB_DIR / meta[name_or_path]["file"]
        if f.exists():
            return f
    ui.fail_exit(
        f"找不到印章: {name_or_path}",
        f"既不是有效文件路径, 也不在印章库中。运行  python seal_lib.py list  查看库内印章, "
        f"或用  python seal_lib.py add  入库",
    )


def cmd_add(a):
    ensure_pil()
    from PIL import Image
    src = Path(a.image)
    if not src.exists():
        ui.fail_exit(f"文件不存在: {src}", "支持 PNG/JPG/扫描件照片")
    try:
        img = Image.open(src)
    except Exception as ex:
        ui.fail_exit(f"无法读取图片: {src.name}", str(ex))
    need_clean = not a.no_clean and is_photo_like(img)
    if need_clean:
        ui.info("检测到扫描件/照片, 去白底清洗中...")
        img = clean_white_bg(img, threshold=a.threshold)
    else:
        img = img.convert("RGBA")
    # 限制入库尺寸(盖 PDF 足够, 控制文件体积)
    if max(img.size) > 1600:
        ratio = 1600 / max(img.size)
        img = img.resize((int(img.width * ratio), int(img.height * ratio)))
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{a.name}.png"
    out = LIB_DIR / fname
    if out.exists() and not a.replace:
        ui.fail_exit(f"库中已有同名印章: {a.name}", "加 --replace 覆盖, 或换个名字")
    img.save(out)
    meta = load_meta()
    meta[a.name] = {
        "file": fname,
        "type": a.type,
        "size": f"{img.width}x{img.height}",
        "cleaned": need_clean,
        "added": time.strftime("%Y-%m-%d %H:%M"),
        "source": src.name,
    }
    save_meta(meta)
    ui.ok(f"已入库: {ui.cyan(a.name)}  {ui.grey(f'({a.type} · {img.width}x{img.height}' + (' · 已去底' if need_clean else '') + ')')}")
    print(f"  {ui.grey('↳ 之后盖章: python pdf_seal.py stamp 合同.pdf --seal ' + a.name)}")


def cmd_list(a):
    meta = load_meta()
    if not meta:
        ui.info("印章库为空。添加第一个印章:")
        print(f"  {ui.grey('$')} python seal_lib.py add 公司公章 章.png")
        print(f"  {ui.grey('$')} python seal_lib.py add 我的签名 签名扫描.jpg --type sign")
        return
    print(f"\n  {ui.bold('印章库')}  {ui.grey(str(LIB_DIR))}")
    print(f"  {ui.grey('─' * 62)}")
    for name, m in meta.items():
        f = LIB_DIR / m["file"]
        exists = ui.green("✔") if f.exists() else ui.red("✘ 文件丢失")
        tag = "印章" if m.get("type") == "seal" else "签名"
        extra = m.get("size", "?") + (" · 已去底" if m.get("cleaned") else "")
        print(f"  {exists}  {ui.cyan(ui.bold(name))}  {ui.grey(f'[{tag}] {extra}')}")
    print()


def cmd_remove(a):
    meta = load_meta()
    if a.name not in meta:
        ui.fail_exit(f"库中没有: {a.name}", "运行 python seal_lib.py list 查看已有印章")
    m = meta.pop(a.name)
    f = LIB_DIR / m["file"]
    if f.exists():
        f.unlink()
    save_meta(meta)
    ui.ok(f"已删除: {a.name}")


def main():
    ap = argparse.ArgumentParser(
        description="印章库管理 —— 章/签名图片扫描件统一入库, 盖章时按名字直接调用",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python seal_lib.py add 公司公章 印章扫描.jpg        # 扫描件自动去白底\n"
               "  python seal_lib.py add 我的签名 签名照片.png --type sign\n"
               "  python seal_lib.py list                            # 查看库内印章\n"
               "  python seal_lib.py remove 旧公章\n"
               "入库后盖章: python pdf_seal.py stamp 合同.pdf --seal 公司公章",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("add", help="添加印章/签名图片入库")
    p1.add_argument("name", help="印章名称(盖章时引用, 如 公司公章)")
    p1.add_argument("image", help="图片路径(PNG/JPG/扫描件照片)")
    p1.add_argument("--type", choices=["seal", "sign"], default="seal", help="类型: seal 印章 / sign 签名(默认 seal)")
    p1.add_argument("--no-clean", action="store_true", help="跳过自动去白底(图片本身是透明底时用)")
    p1.add_argument("--threshold", type=int, default=205, help="去底亮度阈值 0-255(默认 205, 偏白背景可调低)")
    p1.add_argument("--replace", action="store_true", help="覆盖同名印章")

    sub.add_parser("list", help="查看印章库")
    p3 = sub.add_parser("remove", help="删除印章")
    p3.add_argument("name", help="要删除的印章名称")

    a = ap.parse_args()
    ui.banner("印章库", {"add": "添加印章", "list": "查看印章", "remove": "删除印章"}[a.cmd])
    if a.cmd == "add":
        cmd_add(a)
    elif a.cmd == "list":
        cmd_list(a)
    else:
        cmd_remove(a)


if __name__ == "__main__":
    main()
