# 课程复习讲义合集

把课程讲义、作业与真题，用 AI 整理成可直接打印的 LaTeX 复习精讲，统一套用同一套排版皮肤。目前收录两份，后续按课程继续增加。

| 课程 | 讲义 | 页数 | 结构 | 文件 |
| --- | --- | --- | --- | --- |
| 普通物理 1 & 2 | 普通物理复习精讲讲义 | 166 | 6 部分 · 11 章 · 44 道综合大题 | [PDF](普通物理/普通物理复习精讲讲义.pdf) |
| 概率论 | 概率论复习精讲讲义 | 140 | 定义 / 定理 / 证明思路 / 易混辨析 / 综合题 | [PDF](概率论/概率论复习精讲讲义.pdf) |

<p>
<img src="assets/cover-physics.png" width="46%" alt="普通物理讲义封面">
<img src="assets/cover-probability.png" width="46%" alt="概率论讲义封面">
</p>

## 统一排版皮肤

- **五色盒子体系**：定理命题（克莱因蓝）、定义（青松绿）、证明思路（石板灰）、注意与易混（琥珀棕）、综合大题（靛青紫）；正文用 `#1E293B` 深灰黑而非纯黑，长时间阅读不刺眼。
- **12pt 舒适字号**：`ctexart` 的 `zihao=-4`（小四），`\linespread{1.3}` + `\parskip=5pt`；盒子内外同号，表格默认正文字号，仅超宽表格降为 `\small`。
- **盒子内零首行缩进**：`\tcbset{before upper={\setlength{\parindent}{0pt}}}`，让"易混：""证明思路："干净顶格。
- **符号不依赖字体**：`▲`（注意）与 `▷`（思路）改用 TikZ 绘制的矢量三角，避免 `unicode-math` 下中文字体缺字变空白。
- **排版自愈**：编译后读 `log` 的 Overfull 警告，脚本自动缩放超宽表格、重算列宽、把超宽行间公式包进 `\resizebox`，直到零溢出。
- 深蓝 TikZ 封面 + 两级彩色目录 + 部分扉页，页眉显示书名与当前章。

## 目录约定

```
课程名/
├── <课程>复习精讲.md        # 合订后的 md 源（可直接改）
├── <课程>复习精讲讲义.pdf   # 编译成品
├── build_<课程>.py          # 从 docx 抽取 markdown 块并合订
└── extra_<课程>.tex         # 该课程的封面文案、页眉、部分扉页
工具/
├── style.tex                # 全站共用的排版皮肤
├── beautify.py              # 结构化段落 → LaTeX 盒子
├── fit_tables.py            # 超宽表格自动 \small / 换行
├── fix_colwidth.py          # 表格列宽重算
└── fit_display_math.py      # 超宽行间公式自动缩放
assets/                      # README 用的封面预览图
```

## 新增一份讲义的标准流程

1. 把与 AI 定稿的对话导出成 docx，用 `build_<课程>.py` 抽出全部 markdown 代码块，按"部分 / 章 / 题"合订成一份 md。
2. `python 工具/beautify.py <课程>复习精讲.md <课程>_beauty.md`：把 `**定义…**`、`**定理（…）**`、`**证明思路**`、`▲` 警示、题库五段式自动包进 `defbox / thmbox / proofbox / warnbox / probbox`。
3. `pandoc <课程>_beauty.md -s -o <课程>.tex -H 工具/style.tex -H <课程>/extra_<课程>.tex --wrap=none`。
4. 首编译后按 log 自愈，每轮都用同一次编译的 log：`fit_tables.py` → `fix_colwidth.py` → `fit_display_math.py`，每次之后重编译。
5. 编译到零 `!` 错误、零 Overfull，把 PDF 放进课程文件夹，并在本页表格加一行。

## 环境

TeX Live 2025（`ctex`、`tcolorbox`、`tikz`、`booktabs`、`longtable`）、pandoc 3.x、Python 3 + `pypandoc`、`PyMuPDF`。命令细节见各课程 `build_*.py` 顶部注释。

## 许可

讲义正文采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.zh) 许可，脚本与 TeX 皮肤采用 MIT 许可。