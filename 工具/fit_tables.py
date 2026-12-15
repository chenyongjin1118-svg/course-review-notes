# -*- coding: utf-8 -*-
"""表格里单元格超宽时，把对应 longtable 整体字号降到 \\small。
不能把字号命令插进 longtable 环境内部（会破坏 \\toprule/\\noalign），
所以在环境外围套一层花括号分组。

用法: python fit_tables.py <file.tex> <file.log>
"""
import re
import sys

TEX = sys.argv[1] if len(sys.argv) > 1 else "beauty.tex"
LOG = sys.argv[2] if len(sys.argv) > 2 else "beauty.log"

lines = open(TEX, encoding="utf-8").read().split("\n")
log = open(LOG, encoding="utf-8", errors="ignore").read()

spans = sorted({int(m.group(1)) for m in re.finditer(
    r"Overfull \\hbox \([\d.]+pt too wide\) in paragraph at lines (\d+)--(\d+)", log)}, reverse=True)
print("paragraph overflows at:", spans)


def find_envs(ls):
    envs, i = [], 0
    while i < len(ls):
        if ls[i].startswith("\\begin{longtable}"):
            j = i
            while j < len(ls) and "\\end{longtable}" not in ls[j]:
                j += 1
            envs.append((i, j))
            i = j + 1
        else:
            i += 1
    return envs


changed = 0
for pos in spans:                      # 从后往前改
    idx = pos - 1
    for (s, e) in find_envs(lines):
        if s <= idx <= e:
            if s > 0 and lines[s - 1].strip() == "{\\small":
                break
            lines.insert(e + 1, "}")
            lines.insert(s, "{\\small")
            changed += 1
            break

open(TEX, "w", encoding="utf-8").write("\n".join(lines))
print("tables shrunk:", changed)