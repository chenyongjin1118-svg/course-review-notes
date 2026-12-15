# -*- coding: utf-8 -*-
"""beautify.py —— 把 Probability_Review_Handbook（概率论复习精讲讲义.md）改写成
配 style.tex 的「结构化盒子」版本：
  Definition            -> \begin{defbox}{...}
  Theorem/Proposition/Lemma/Corollary -> \begin{thmbox}{...}
  「证明思路」条目        -> \begin{proofbox}
  ▲ 注意 / ▲ 易混 / ▲ 反例 -> \begin{warnbox}
  第三部分大题           -> probbox / hintbox / warnbox
另外在正文最前面插入 TikZ 封面与两级目录。
"""
import re
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "概率论复习精讲讲义.md")
DST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "概率论复习精讲讲义_beauty.md")

LAB_WORDS = "定义|定理|命题|引理|推论|定律|性质"
LEAD_RE = re.compile(r"^\*\*(%s)([^*]*?)\*\*\s*(.*)$" % LAB_WORDS, re.S)
MARK_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
HEAD_RE = re.compile(r"^#{1,6}\s")
PROB_HEAD_RE = re.compile(r"^#+\s*题\s*\d+")

YAML = """---
documentclass: ctexart
classoption:
  - UTF8
  - zihao=-4
geometry: "a4paper, left=2.2cm, right=2.2cm, top=2.3cm, bottom=2.3cm"
colorlinks: true
---"""

PROOF_LABEL = "**「证明思路」**"
PROOF_RE = re.compile(r"^\*\*(证明思路|证明)\*\*\s*[：:]?\s*")

stats = {}


def bump(k, n=1):
    stats[k] = stats.get(k, 0) + n


# ---------- 基础工具 ----------
def esc_title(s):
    """标题里只转义正文中的 LaTeX 特殊字符，$...$ 内部原样保留。"""
    out, in_math = [], False
    for ch in s:
        if ch == "$":
            in_math = not in_math
            out.append(ch)
            continue
        if not in_math and ch in "&%#_":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def strip_colon(s):
    s = s.strip()
    return s[1:].lstrip() if s[:1] in ("：", ":") else s


def btype(b):
    s = b[0]
    if HEAD_RE.match(s):
        return "heading"
    if re.match(r"^-{3,}$", s.strip()):
        return "hr"
    if s.strip().startswith("|"):
        return "table"
    if s.strip().startswith(">"):
        return "quote"
    if s.strip().startswith("$$"):
        return "math"
    if MARK_RE.match(s):
        return "list"
    return "para"


def split_blocks(lines):
    blocks, cur = [], []
    for ln in lines:
        if ln.strip() == "":
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)
    return blocks


def kind_of(content):
    c = content.lstrip()
    if c.startswith(PROOF_LABEL) or PROOF_RE.match(c):
        return "proof"
    if c.startswith("▲"):
        return "warn"
    if LEAD_RE.match(c):
        return "lead"
    return "other"


# ---------- 列表解析 ----------
def parse_list(lines):
    roots, stack = [], []
    for ln in lines:
        m = MARK_RE.match(ln)
        if m:
            node = {
                "indent": len(m.group(1)),
                "marker": m.group(2),
                "content": m.group(3),
                "extra": [],
                "sub": [],
            }
            while stack and stack[-1]["indent"] >= node["indent"]:
                stack.pop()
            (stack[-1]["sub"] if stack else roots).append(node)
            stack.append(node)
        elif stack:
            stack[-1]["extra"].append(ln)
    return roots


def serialize(node, dedent=0):
    pad = max(node["indent"] - dedent, 0)
    lines = [" " * pad + node["marker"] + " " + node["content"]]
    lines += [ln[min(dedent, len(ln) - len(ln.lstrip())):] if dedent else ln for ln in node["extra"]]
    for c in node["sub"]:
        lines += serialize(c, dedent)
    return lines


def proof_block(content, extra):
    c = content.lstrip()
    if c.startswith(PROOF_LABEL):
        lab = "证明思路"
        rest = strip_colon(c[len(PROOF_LABEL):])
    else:
        m = PROOF_RE.match(c)
        lab = m.group(1)
        rest = strip_colon(c[m.end():])
    first = "**▷ %s：**  " % lab + rest
    body = [first] + [l.strip() for l in extra if l.strip()]
    return ["\\begin{proofbox}", "\n".join(body), "\\end{proofbox}"], "proof"


def warn_block(content, extra):
    body = [content.strip()] + [l.strip() for l in extra if l.strip()]
    return ["\\begin{warnbox}", "\n".join(body), "\\end{warnbox}"], "warn"


def lead_block(content, extra, indent):
    m = LEAD_RE.match(content.strip())
    title = (m.group(1) + m.group(2)).strip()
    body = strip_colon(m.group(3))
    env = "defbox" if m.group(1) == "定义" else "thmbox"
    chunks = []
    if body:
        chunks.append(body)
    if extra:
        chunks.append("\n".join(l.strip() for l in extra if l.strip()))
    kept, extracted = [], []
    for c in sub_items(content):
        pass
    return title, env, chunks


def render_items(nodes, out, indent_base=0):
    for node in nodes:
        k = kind_of(node["content"])
        if k == "proof":
            blk, tag = proof_block(node["content"], node["extra"])
            out.extend(blk)
            bump(tag)
        elif k == "warn":
            blk, tag = warn_block(node["content"], node["extra"])
            out.extend(blk)
            bump(tag)
        elif k == "lead":
            m = LEAD_RE.match(node["content"].strip())
            title = (m.group(1) + m.group(2)).strip()
            body = strip_colon(m.group(3))
            env = "defbox" if m.group(1) == "定义" else "thmbox"
            chunks, extracted = [], []
            if body:
                chunks.append(body)
            if node["extra"]:
                txt = "\n".join(l.strip() for l in node["extra"] if l.strip())
                if txt:
                    chunks.append(txt)
            kept = []
            for c in node["sub"]:
                ck = kind_of(c["content"])
                if ck in ("proof", "warn"):
                    extracted.append(c)
                else:
                    kept.append(c)
            if kept:
                lines = []
                for c in kept:
                    lines += serialize(c, node["indent"] + 2)
                chunks.append("\n".join(lines))
            out.append("\\begin{%s}{%s}" % (env, esc_title(title)))
            out.extend(chunks)
            out.append("\\end{%s}" % env)
            bump(env)
            for c in extracted:
                if kind_of(c["content"]) == "proof":
                    blk, tag = proof_block(c["content"], c["extra"])
                else:
                    blk, tag = warn_block(c["content"], c["extra"])
                out.extend(blk)
                bump(tag)
        else:
            out.append("\n".join(serialize(node, indent_base)))


def sub_items(_):
    return []


# ---------- 段落盒 ----------
def split_cells(s):
    """按 | 切单元格，但 $数学$ 里的 | 不算分隔符。"""
    s = s.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and s.count("$") % 2 == 0:
        s = s[:-1]
    cells, buf, in_math = [], [], False
    for ch in s:
        if ch == "$":
            in_math = not in_math
            buf.append(ch)
        elif ch == "|" and not in_math:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    return cells


def md_table_to_tabular(block):
    """把 markdown 管道表直接翻成 raw LaTeX tabular（盒子内部不能用 longtable）。"""
    rows = []
    for l in block:
        s = l.strip()
        if not s.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|?$", s):        # 分隔行
            continue
        cells = split_cells(s)
        rows.append(cells)
    if not rows:
        return "\n".join(block)
    ncol = max(len(r) for r in rows)
    w = 1.0 / ncol
    spec = "".join(">{\\raggedright\\arraybackslash}p{(\\linewidth - %d\\tabcolsep) * \\real{%.4f}}"
                   % (2 * ncol, w) for _ in range(ncol))
    out = ["\\begin{center}", "\\begin{tabular}{%s}" % spec, "\\toprule"]
    for k, cells in enumerate(rows):
        cells = (cells + [""] * ncol)[:ncol]
        norm = []
        for c in cells:
            c = re.sub(r"\*\*(.+?)\*\*", lambda m: "\\textbf{" + m.group(1) + "}", c)
            norm.append(c)
        out.append(" & ".join(norm) + " \\\\")
        if k == 0:
            out.append("\\midrule")
    out += ["\\bottomrule", "\\end{tabular}", "\\end{center}"]
    return "\n".join(out)


def para_box(blocks, i):
    first = blocks[i][0]
    m = LEAD_RE.match(first)
    title = (m.group(1) + m.group(2)).strip()
    env = "defbox" if m.group(1) == "定义" else "thmbox"
    body = []
    rest = strip_colon(m.group(3))
    if rest:
        body.append(rest)
    body += blocks[i][1:]

    absorbed, extra_chars, extra_paras = [], 0, 0
    j = i + 1
    while j < len(blocks):
        t = btype(blocks[j])
        if t in ("table", "math"):
            absorbed.append(md_table_to_tabular(blocks[j]) if t == "table" else blocks[j])
            j += 1
            continue
        if t == "para" and extra_paras < 2:
            cand = blocks[j]
            txt = "\n".join(cand)
            bad = (
                LEAD_RE.match(cand[0])
                or any(k in txt for k in ("**Definition", "**Theorem", "**Lemma",
                                          "**Proposition", "**Corollary", "**Remark", "**「",
                                          "**定义", "**定理", "**命题", "**引理", "**推论",
                                          "**定律", "**证明", "**注意", "**易混"))
                or cand[0].startswith(("▲", "★", "**"))
                or len(txt) > 520
                or extra_chars + len(txt) > 760
            )
            if bad:
                break
            absorbed.append(cand)
            extra_chars += len(txt)
            extra_paras += 1
            j += 1
            continue
        break

    out = ["\\begin{%s}{%s}" % (env, esc_title(title))]
    if body:
        out.append("\n".join(body))
    for b in absorbed:
        out.append(b if isinstance(b, str) else "\n".join(b))
    out.append("\\end{%s}" % env)
    bump(env)
    return out, j


# ---------- 引文块 ----------
def quote_box(block):
    lines = [re.sub(r"^>\s?", "", l) for l in block]
    txt = "\n".join(lines).strip()
    if txt.startswith("▲"):
        bump("warn")
        return ["\\begin{warnbox}", txt, "\\end{warnbox}"]
    bump("leadbox")
    return ["\\begin{leadbox}", txt, "\\end{leadbox}"]


# ---------- 第三部分大题 ----------
LABELS = [
    ("**题干**", "probbox"),
    ("**涉及知识点**", "leadbox"),
    ("**思考锦囊**", "hintbox"),
    ("**详解**", "plain"),
    ("**关键与变式**", "warnbox"),
]


def label_of(block):
    s = block.strip()
    for lab, mode in LABELS:
        if s.startswith(lab):
            rem = s[len(lab):].strip()
            if rem[:1] in ("：", ":"):
                rem = rem[1:].lstrip()
            return mode, rem
    return None, None


LABEL_TEXT = {"hintbox": "思考锦囊", "warnbox": "关键与变式", "leadbox": "涉及知识点"}


def build_problem(title, seg):
    segs, cur_mode, cur = [], None, []
    for blk in seg:
        mode, rem = label_of(blk)
        if mode is None:
            cur.append(blk)
            continue
        segs.append((cur_mode, cur))
        cur_mode, cur = mode, []
        if rem:
            cur.append(rem)
    segs.append((cur_mode, cur))

    out = []
    for mode, blks in segs:
        blks = [b for b in blks if b.strip() not in ("\\divider", "")]
        if not blks and mode not in ("probbox",):
            continue
        if mode == "probbox":
            out.append("\\begin{probbox}{%s}" % esc_title(title))
            out.extend(blks)
            out.append("\\end{probbox}")
            bump("probbox")
        elif mode in LABEL_TEXT:
            out.append("\\begin{%s}" % mode)
            out.append("**%s**：" % LABEL_TEXT[mode])
            out.extend(blks)
            out.append("\\end{%s}" % mode)
            bump(mode)
        elif mode == "plain":
            out.append("\\textbf{\\textcolor{ProbMain}{详解}}")
            out.extend(blks)
        else:
            out.extend(blks)
    return out


def process_problems(blocks):
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        if PROB_HEAD_RE.match(b.strip()):
            title = b.strip().lstrip("#").strip()
            j = i + 1
            while j < len(blocks) and not blocks[j].lstrip().startswith("#"):
                j += 1
            out += build_problem(title, blocks[i + 1:j])
            i = j
        else:
            out.append(b)
            i += 1
    return out


# ---------- 主流程 ----------
def fix_bold(text):
    """pandoc 对中文段落的 **粗体** 偶有解析失败（尤其夹着 $数学$ 时），
    统一在 md 阶段就把配对的 **…** 换成原样 \\textbf{…}，保证一定加粗。
    行内公式先抽成占位符，避免粗体跨公式时被打断。"""
    BOLD = re.compile(r"\*\*(?!\*)(.+?)\*\*", re.S)
    MATH = re.compile(r"\$[^$\n]*\$")
    PH = "\x00"
    out = []
    for line in text.split("\n"):
        if "**" not in line:
            out.append(line)
            continue
        store = []

        def keep(m):
            store.append(m.group(0))
            return "%s%d%s" % (PH, len(store) - 1, PH)

        def esc(s):
            for a, b in (("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_")):
                s = s.replace(a, b)
            return s

        tmp = MATH.sub(keep, line)
        if tmp.count("**") % 2 == 0:
            tmp = BOLD.sub(lambda m: "\\textbf{" + esc(m.group(1)) + "}", tmp)
        out.append(re.sub(PH + r"(\d+)" + PH,
                          lambda m: store[int(m.group(1))], tmp))
    return "\n".join(out)


def polish(blocks):
    """把一级标题（第 X 部分）改成设计好的部分扉页，并清掉多余的分页命令。"""
    res = []
    for b in blocks:
        s = b.strip()
        if s.startswith("# ") and not s.startswith("##"):
            title = s[2:].strip()
            a, c = (title.split("：", 1) + [""])[:2] if "：" in title else (title, "")
            res.append("\\partpage{%s}{%s}" % (a.strip(), c.strip()))
            continue
        if s.startswith("\\newpage"):
            prev = res[-1].strip() if res else ""
            if (not prev or prev.startswith("\\newpage")
                    or prev.startswith("\\partpage") or prev.startswith("#")
                    or prev.startswith("\\tableofcontents")):
                continue
            res.append("\\newpage")
            continue
        res.append(b)
    # 收尾：最后一个块如果是 \newpage 也去掉
    while res and res[-1].strip() == "\\newpage":
        res.pop()
    return res


def space_out(text):
    """表格 / 环境如果紧贴上一行文字，pandoc 会把它当普通段落吞掉。
    这里统一在它们前面补一个空行。"""
    out = []
    for line in text.split("\n"):
        s = line.lstrip()
        need = s.startswith("|") or s.startswith("\\begin{") or s.startswith("$$")
        if need and out and out[-1].strip():
            prev = out[-1].lstrip()
            if not (prev.startswith("|") or prev.startswith("\\begin{")
                    or prev.startswith("\\end{") or prev.startswith("$")):
                out.append("")
        out.append(line)
    return "\n".join(out)


def fix_symbols(text):
    """▲ / ▷ 中文字体常缺字，换成数学矢量符号并上色。"""
    TRI_UP = "\\textcolor{WarnMain}{\\symtriup}\\ "
    TRI_RI = "\\textcolor{ProofMain}{\\symtriri}\\ "
    return text.replace("▲", TRI_UP).replace("▷", TRI_RI)


def main():
    raw = open(SRC, encoding="utf-8").read()
    # 去掉原 YAML（含 title，会触发 pandoc 的 \maketitle），换成不带标题的版本
    body = re.sub(r"^---\n.*?\n---\n", "", raw, count=1, flags=re.S)
    blocks = split_blocks(body.split("\n"))

    out = []
    i = 0
    while i < len(blocks):
        b, t = blocks[i], btype(blocks[i])
        if t == "para" and LEAD_RE.match(b[0]):
            res, i = para_box(blocks, i)
            out.extend(res)
        elif t == "list":
            render_items(parse_list(b), out)
            i += 1
        elif t == "quote":
            out.extend(quote_box(b))
            i += 1
        elif t == "hr":
            out.append("\\divider")
            bump("divider")
            i += 1
        elif t == "para" and (b[0].lstrip().startswith("**「证明思路」**")
                              or PROOF_RE.match(b[0].lstrip())):
            blk, tag = proof_block(b[0].lstrip(), b[1:])
            out.extend(blk)
            bump(tag)
            i += 1
        elif t == "para" and b[0].lstrip().startswith("▲"):
            blk, tag = warn_block(b[0].strip(), b[1:])
            out.extend(blk)
            bump(tag)
            i += 1
        else:
            out.append("\n".join(b))
            i += 1

    out = process_problems(out)
    out = polish(out)

    head = [YAML, "\\makecover", "\\tableofcontents", "\\newpage"]
    doc = "\n\n".join(head + [x for x in out if x.strip()]) + "\n"
    doc = fix_bold(doc)
    doc = space_out(doc)
    doc = fix_symbols(doc)
    open(DST, "w", encoding="utf-8").write(doc)
    print("written:", DST, len(doc), "chars")
    print("boxes:", stats)


if __name__ == "__main__":
    main()