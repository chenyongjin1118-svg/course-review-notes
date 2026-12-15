# -*- coding: utf-8 -*-
"""从更新后的 对话.docx 抽取 25 个定稿 markdown 代码块，按「方案一」合成
《普通物理 1 & 2 复习精讲讲义.md》：
  物理 1：6 个模块（第 1–6 章）+ 第二部分蓝图 + 第三部分题库（22 题）
  物理 2：5 个模块（第 7–11 章）+ 第二部分蓝图 + 第三部分题库
六个「部分」用 \\partpage 生成扉页，模块标题重编为「第 N 章」。
"""
import os
import re
import sys

import build_handbook as bh

DOCX = r"C:\Users\lenovo\Desktop\对话.docx"
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "普通物理复习精讲.md")

PARTS = [
    ("第一部分：普通物理 1 · 基础知识精讲", "上册 · 力学、刚体、引力、流体、振动与波、热学"),
    ("第二部分：普通物理 1 · 知识大厦蓝图与易错扫雷", "上册 · 三条主线、易错清单与做题心法"),
    ("第三部分：普通物理 1 · 融会贯通综合题库", "上册 · 22 道跨章综合题"),
    ("第四部分：普通物理 2 · 基础知识精讲", "下册 · 静电场、电路、磁场、电磁感应与光学"),
    ("第五部分：普通物理 2 · 知识大厦蓝图与易错扫雷", "下册 · 主线脉络、易错清单与做题心法"),
    ("第六部分：普通物理 2 · 融会贯通综合题库", "下册 · 22 道跨章综合题"),
]


def split_title(line):
    """# 物理 1 复习精讲｜第一模块（第 1–2 讲）：运动学…  ->  (章标题, 讲次)"""
    t = re.sub(r"^#\s*", "", line).strip()
    t = t.split("｜")[-1].strip()
    lec = ""
    m = re.search(r"（([^）]*讲[^）]*)）", t)
    if m:
        lec = m.group(1)
    if "：" in t:
        t = t.split("：", 1)[1]
    t = re.sub(r"（[^）]*讲[^）]*）", "", t).strip()
    return t, lec


def prep(block, drop_title=True, chapter=None):
    lines = bh.strip_rule_edges(list(block))
    # 去掉模块自带的 "# …" 总标题
    if drop_title:
        for k, l in enumerate(lines):
            if re.match(r"^#\s", l):
                lines.pop(k)
                break
    while lines and not lines[0].strip():
        lines.pop(0)
    out = []
    if chapter:
        out += [chapter, ""]
    out += bh.demote(lines)
    return out


def main():
    lines = bh.docx_to_lines(DOCX)
    blocks = bh.extract_blocks(lines)
    assert len(blocks) == 25, len(blocks)

    p1_mods = blocks[0:6]
    p1_part2 = blocks[11]
    p1_part3 = blocks[13:19]

    p2_mods = blocks[6:11]
    p2_part2 = blocks[12]
    p2_part3 = blocks[19:25]

    parts = []
    n = 0

    def add_mods(mods):
        nonlocal n
        for b in mods:
            n += 1
            t, lec = split_title(b[0])
            chap = "## 第 %d 章　%s%s" % (n, t, "（%s）" % lec if lec else "")
            parts.append("\n".join(prep(b, True, chap)) + "\n")

    parts.append("# %s\n" % PARTS[0][0])
    add_mods(p1_mods)
    parts.append("# %s\n" % PARTS[1][0])
    parts.append("\n".join(prep(p1_part2, True)) + "\n")
    parts.append("# %s\n" % PARTS[2][0])
    for b in p1_part3:
        parts.append("\n".join(prep(b, True)) + "\n")

    parts.append("# %s\n" % PARTS[3][0])
    add_mods(p2_mods)
    parts.append("# %s\n" % PARTS[4][0])
    parts.append("\n".join(prep(p2_part2, True)) + "\n")
    parts.append("# %s\n" % PARTS[5][0])
    for b in p2_part3:
        parts.append("\n".join(prep(b, True)) + "\n")

    md = "\n".join(parts)
    md = md.replace("⭐", "★")
    md = re.sub(r"\\tag\{([^{}]*)\}", lambda m: r"\qquad\qquad(" + m.group(1) + ")", md)
    md = md.replace(r"\mathbb{1}", r"\mathbbm{1}")
    md = re.sub(r"(_)\s*(\\mathbb\{[^{}]*\})", r"\1{\2}", md)
    md, added = bh.normalize(md)
    md = re.sub(r"\n{3,}", "\n\n", md)

    open(OUT, "w", encoding="utf-8").write(md)
    print("blocks:", len(blocks), "chapters:", n)
    print("chars:", len(md))
    print("headings:", {k: len(re.findall(r"(?m)^#{%d}\s" % k, md)) for k in range(1, 5)})
    print("题数:", len(re.findall(r"(?m)^#+\s*题\s*\d+", md)))
    print("blank lines added:", added)


if __name__ == "__main__":
    main()