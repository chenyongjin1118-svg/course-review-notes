# -*- coding: utf-8 -*-
"""表格里单元格超宽时，按各列内容长度重新分配列宽（总和不变）。

用法: python fix_colwidth.py <file.tex> <file.log>
对 log 中报 "in paragraph at lines A--B" 且该行落在 longtable 里的情况，
用列内容的最大字符长度做权重（开平方软化），把列宽重新分配。
"""
import re
import sys

TEX = sys.argv[1] if len(sys.argv) > 1 else "beauty.tex"
LOG = sys.argv[2] if len(sys.argv) > 2 else "beauty.log"

lines = open(TEX, encoding="utf-8").read().split("\n")
log = open(LOG, encoding="utf-8", errors="ignore").read()

bad = sorted({int(m.group(1)) for m in re.finditer(
    r"Overfull \\hbox \([\d.]+pt too wide\) in paragraph at lines (\d+)--\d+", log)},
    reverse=True)


def table_span(idx):
    s = idx
    while s >= 0 and "\\begin{longtable}" not in lines[s]:
        s -= 1
    if s < 0:
        return None
    e = idx
    while e < len(lines) and "\\end{longtable}" not in lines[e]:
        e += 1
    return s, e


def clean(cell):
    cell = re.sub(r"\\[a-zA-Z]+\*?", "", cell)
    cell = re.sub(r"[\\${}()\[\]^_]", "", cell)
    return len(cell.strip())


done = set()
for pos in bad:
    span = table_span(pos - 1)
    if not span or span in done:
        continue
    s, e = span
    done.add(span)
    # 表头之前的列定义行（含 \real{...}）到表体起始
    head = "\n".join(lines[s:min(s + 12, e)])
    ncol = len(re.findall(r"\\real\{[\d.]+\}", head))
    if ncol == 0:
        continue
    SKIP = re.compile(r"^\s*\\(toprule|midrule|bottomrule|endhead|endfirsthead|endfoot|endlastfoot|caption|hline)")
    rows = [l for l in lines[s:e]
            if l.count("&") >= ncol - 1 and not SKIP.match(l)]
    lens = [1] * ncol
    for r in rows:
        cells = r.split("&")
        if len(cells) < ncol:
            continue
        for k in range(ncol):
            lens[k] = max(lens[k], clean(cells[k]))
    w = [max(v, 6) ** 0.55 for v in lens]
    tot = sum(w)
    new = [max(0.085, min(0.46, 0.985 * x / tot)) for x in w]
    tot2 = sum(new)
    new = [x / tot2 for x in new]
    k = 0
    for i in range(s, min(s + 12, e)):
        def rep(m):
            global k
            v = new[k] if k < ncol else 0.2
            k += 1
            return "\\real{%.4f}" % v
        lines[i] = re.sub(r"\\real\{[\d.]+\}", rep, lines[i])
    print("rebalanced table at lines %d-%d -> %s" % (s + 1, e + 1,
          [round(x, 3) for x in new]))

open(TEX, "w", encoding="utf-8").write("\n".join(lines))
print("tables rebalanced:", len(done))