# -*- coding: utf-8 -*-
"""lingluan-pdf-seal 统一控制台 UI —— 科技风

所有工具脚本共享的视觉模块: 横幅 / 状态行 / 进度条 / 统计面板 / 交互询问。
终端不支持彩色时自动降级为纯文本(NO_COLOR 环境变量可强制关闭彩色)。
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if os.name == "nt":
    os.system("")  # 激活 Windows 终端 ANSI 转义支持

_COLOR = not os.environ.get("NO_COLOR") and (sys.stdout.isatty() or os.name == "nt")


def _c(code, s):
    return f"\033[{code}m{s}\033[0m" if _COLOR else str(s)


def bold(s):   return _c(1, s)
def dim(s):    return _c(2, s)
def cyan(s):   return _c("96", s)
def blue(s):   return _c("94", s)
def green(s):  return _c("92", s)
def yellow(s): return _c("93", s)
def red(s):    return _c("91", s)
def grey(s):   return _c("90", s)


def banner(title, sub=""):
    """工具横幅, 每个脚本启动时调用一次"""
    line = "━" * 64
    print(f"\n{cyan(bold('  ┏' + line))}")
    head = f"  ┃  ⚡ {bold(title)}"
    if sub:
        head += f"   {grey(sub)}"
    print(head)
    print(f"{cyan('  ┗' + line)}\n")


def ok(msg):   print(f"  {green(bold('✔'))} {msg}")
def info(msg): print(f"  {cyan('▸')} {msg}")
def warn(msg): print(f"  {yellow(bold('⚠'))} {yellow(msg)}")
def err(msg):  print(f"  {red(bold('✘'))} {red(msg)}")
def item(msg): print(f"  {grey('·')} {msg}")


def summary(title, lines):
    """执行结果统计面板"""
    print(f"\n  {cyan(bold('┏━ ' + title + ' ' + '━' * max(4, 46 - len(title) * 2)))}")
    for ln in lines:
        print(f"  {cyan('┃')}  {ln}")
    print(f"  {cyan('┗' + '━' * 50)}\n")


class Bar:
    """进度条(仅终端交互时显示, 管道输出时静默)"""

    def __init__(self, total, label="处理中", width=26):
        self.total = max(total, 1)
        self.label = label
        self.width = width
        self.tty = sys.stdout.isatty()
        if self.tty:
            self._draw(0)

    def _draw(self, i):
        pct = min(i / self.total, 1.0)
        fill = round(pct * self.width)
        bar = "█" * fill + "░" * (self.width - fill)
        print(f"\r  {cyan(self.label)} {cyan(bar)} {pct * 100:5.1f}%   ",
              end="", flush=True)

    def update(self, i):
        if self.tty:
            self._draw(i)

    def close(self):
        if self.tty:
            print("\r" + " " * 60 + "\r", end="", flush=True)


def ask(prompt, default=None):
    """交互输入"""
    suffix = f" {grey(f'[{default}]')}" if default else ""
    val = input(f"  {cyan(bold('?'))} {prompt}{suffix}: ").strip()
    return val or default


def confirm(prompt, default=False):
    """交互确认"""
    hint = "Y/n" if default else "y/N"
    val = input(f"  {yellow(bold('?'))} {prompt} {grey(f'({hint})')}: ").strip().lower()
    if val in ("y", "yes", "是"):
        return True
    if val in ("n", "no", "否"):
        return False
    return default


def fail_exit(msg, hint=""):
    """错误并退出"""
    err(msg)
    if hint:
        print(f"  {grey('↳ ' + hint)}")
    sys.exit(1)


def fmt_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} PB"
