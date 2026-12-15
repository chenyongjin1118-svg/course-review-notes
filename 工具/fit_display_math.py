# -*- coding: utf-8 -*-
"""把 .tex 中「超出行宽的行间公式」用 adjustbox 自动缩到版心宽度。
依据 .log 里 "Overfull \\hbox ... detected at line N" 精确定位，避免误伤其他内容。

用法: python fit_display_math.py <file.tex> <file.log>
"""
import re
import sys

TEX = sys.argv[1] if len(sys.argv) > 1 else "handbook.tex"
LOG = sys.argv[2] if len(sys.argv) > 2 else "handbook.log"

tex = open(TEX, encoding="utf-8").read()
lines = tex.split("\n")
log = open(LOG, encoding="utf-8", errors="ignore").read()

bad = sorted({int(m) for m in
              re.findall(r"Overfull \\hbox \([\d.]+pt too wide\) detected at line (\d+)", log)})
print("display-math overflow lines:", bad)

disp = re.compile(r"\\\[(.+?)\\\]")
wrapped = 0
for n in sorted(bad, reverse=True):
    ln = lines[n - 1]
    if "\\[" not in ln:
        continue

    def repl(m):
        body = m.group(1).strip()
        if len(body) < 40:
            return m.group(0)
        return ("\\begin{center}\\adjustbox{max width=\\linewidth}{$\\displaystyle "
                + body + "$}\\end{center}")

    new_ln = disp.sub(repl, ln)
    if new_ln != ln:
        lines[n - 1] = new_ln
        wrapped += 1

open(TEX, "w", encoding="utf-8").write("\n".join(lines))
print("wrapped lines:", wrapped)