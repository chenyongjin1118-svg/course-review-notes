# -*- coding: utf-8 -*-
"""按对话里「方案一」的抽取规则，从 对话.docx 提取 17 个定稿 markdown 代码块，
合订为 Probability_Review_Handbook.md（含 YAML 封面、三大部分、层级降级与 \\newpage）。"""
import re
import zipfile
import html
import os

DOCX = r"C:\Users\lenovo\Desktop\对话.docx"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(OUT_DIR, "raw_chat.txt")
MD = os.path.join(OUT_DIR, "概率论复习精讲讲义.md")


def docx_to_lines(path):
    z = zipfile.ZipFile(path)
    xml = z.read("word/document.xml").decode("utf-8")
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)
    out = []
    for p in paras:
        texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, re.S)
        out.append(html.unescape("".join(texts)))
    return out


def extract_blocks(lines):
    blocks, i = [], 0
    while i < len(lines):
        if lines[i].strip() == "```markdown":
            j = i + 1
            while j < len(lines) and lines[j].strip() != "```":
                j += 1
            blocks.append(lines[i + 1:j])
            i = j + 1
        else:
            i += 1
    return blocks


def strip_rule_edges(lines):
    ls = list(lines)
    while ls and not ls[0].strip():
        ls.pop(0)
    while ls and not ls[-1].strip():
        ls.pop()
    if ls and ls[0].strip() == "---":
        ls.pop(0)
        while ls and not ls[0].strip():
            ls.pop(0)
    while ls and not ls[-1].strip():
        ls.pop()
    if ls and ls[-1].strip() == "---":
        ls.pop()
        while ls and not ls[-1].strip():
            ls.pop()
    return ls


def clean_chapter_title(t):
    t = re.sub(r"^#\s*", "", t).strip()
    t = t.split("——")[0].strip()
    t = t.replace("《概率论基础》", "").strip()
    return t


def demote(lines):
    out = []
    for l in lines:
        m = re.match(r"^(#{2,6})\s+(.*)$", l)
        if m:
            out.append("#" * (len(m.group(1)) + 1) + " " + m.group(2))
        else:
            out.append(l)
    return out


def prep_block(block, kind, title=None):
    lines = strip_rule_edges(block)
    # 定位模块自带的一级总标题
    idx = None
    for k, l in enumerate(lines):
        if re.match(r"^#\s", l):
            idx = k
            break
    if idx is not None:
        raw_title = lines[idx]
        if title == "__drop__":
            lines.pop(idx)
        else:
            new_title = title if title else clean_chapter_title(raw_title)
            lines[idx] = "%%CH%%" + new_title
    lines = demote(lines)
    lines = [re.sub(r"^%%CH%%", "## ", l) if l.startswith("%%CH%%") else l for l in lines]
    return lines


def normalize(md):
    """补上缺失的空行：让紧跟段落的列表、标题、表格、引用块能被 pandoc 正确识别为独立块。"""
    lines = md.split("\n")
    out = []
    prev = ""
    added = 0
    math_depth = 0
    in_fence = False
    list_re = re.compile(r"^[-*+]\s|^\d+[.)]\s")

    def is_marker(s):
        return bool(list_re.match(s)) or s.startswith("#") or s.startswith(">") or s.startswith("|")

    for l in lines:
        s = l.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            out.append(l)
            prev = s
            continue
        if in_fence:
            out.append(l)
            prev = s
            continue
        if math_depth > 0 or s.startswith("$$"):
            out.append(l)
            if s.count("$$") % 2 == 1:
                math_depth = 1 - math_depth
            if math_depth == 0 and s:
                prev = s
            continue
        if s and prev and is_marker(s):
            same_block = False
            if list_re.match(s) and list_re.match(prev):
                same_block = True
            if s.startswith(">") and prev.startswith(">"):
                same_block = True
            if s.startswith("|") and prev.startswith("|"):
                same_block = True
            if not same_block:
                out.append("")
                added += 1
        # 分隔线 --- 紧跟段落时会被 pandoc 解析成 setext 二级标题，必须空行隔开
        if s in ("---", "***", "___") and prev:
            out.append("")
            added += 1
        out.append(l)
        if s:
            prev = s
    return "\n".join(out), added


def main():
    lines = docx_to_lines(DOCX)
    open(RAW, "w", encoding="utf-8").write("\n".join(lines))
    blocks = extract_blocks(lines)
    assert len(blocks) == 17, len(blocks)

    ch1 = blocks[0] + blocks[1] + blocks[2]
    ch2 = blocks[3] + blocks[4]
    chs = [ch1, ch2] + blocks[5:10]          # 第 1–7 章
    part2 = blocks[10]
    part3 = blocks[11:17]                     # 规划表 + 6 批题目

    parts = []
    parts.append("---\n"
                 'title: "《概率论基础》复习精讲讲义"\n'
                 'subtitle: "第一部分 基础知识深度精讲 · 第二部分 知识蓝图与易错扫雷 · 第三部分 融会贯通大综合题库"\n'
                 'date: "2026 年 12 月"\n'
                 "documentclass: ctexart\n"
                 "classoption:\n  - UTF8\n"
                 "fontsize: 10.5pt\n"
                 'geometry: "a4paper,left=2.0cm,right=2.0cm,top=2.2cm,bottom=2.2cm"\n'
                 "colorlinks: true\n"
                 "---\n")

    parts.append("\\newpage\n# 第一部分：全书基础知识深度精讲\n")
    for b in chs:
        parts.append("\\newpage\n" + "\n".join(prep_block(b, "chapter")) + "\n")

    parts.append("\\newpage\n# 第二部分：知识大厦宏伟蓝图、易错扫雷与做题心法\n")
    parts.append("\n".join(prep_block(part2, "part", "__drop__")) + "\n")

    parts.append("\\newpage\n# 第三部分：融会贯通大综合练习题库（全 25 题）\n")
    for k, b in enumerate(part3):
        if k == 0:
            body = prep_block(b, "part", "__drop__")
        else:
            body = prep_block(b, "batch")
        parts.append("\n".join(body) + "\n")

    md = "\n".join(parts)
    md = md.replace("⭐", "★")
    # \tag{} 不能用在 \[ \] 中，改为行末手工编号
    md = re.sub(r"\\tag\{([^{}]*)\}", lambda m: r"\qquad\qquad(" + m.group(1) + ")", md)
    # \mathbb{1} 依赖 bbm 的 \mathbbm，直接替换最稳（避免在 \int_ 等位置展开出错）
    md = md.replace(r"\mathbb{1}", r"\mathbbm{1}")
    # 下标直接跟 \mathbb{...} 时补花括号（unicode-math 的 \mathbb 在 \int_ 后展开会报错）
    md = re.sub(r"(_)\s*(\\mathbb\{[^{}]*\})", r"\1{\2}", md)
    md, added = normalize(md)

    open(MD, "w", encoding="utf-8").write(md)
    print("blocks:", len(blocks))
    print("chars:", len(md))
    print("headings:", {n: len(re.findall(r"(?m)^#{%d}\s" % n, md)) for n in range(1, 7)})
    print("inserted blank lines:", added)


if __name__ == "__main__":
    main()
