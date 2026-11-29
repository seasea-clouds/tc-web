# -*- coding: utf-8 -*-
"""S06：体积上限 —— 单包 ≤ 60 MB，单语 mdx ≤ 100 KB。

两个红面共用一条规则：站点侧对大包直接拒收，对单文件过大在渲染层截断，
两者都表现为「投稿失败但不给原因」。分档给出具体体积，修复方向不同。
"""
from core.consts import MAX_PACKAGE_BYTES

RULE = "S06"
RULES = [RULE]
PHASE = 10
CATEGORY = "structure"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["sizes"]
SEVERITY = "error"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['package', 'body']}

RATIONALE = {
    RULE: "包级 60 MB 上限来自站点上传接口的实际限制；单语 mdx 100 KB 上限来自"
          "REG16（138 号）48 语包的实测——官方全文型法规单语约 40 KB，超过 100 KB "
          "的样本全部是误把整页 HTML 粘进正文。两个红面合并成一条规则，是因为"
          "修复动作同源（删冗余、拆页），分成两条会让同一篇报两遍。"
          "【REG295 回流 2026-11-25】ta/ka 等三字节 UTF-8 语向在同篇幅官方全文型"
          "法规（67 条）中正文可见字符仅 3.3 万、与 en 的 3.2 万相当，却因每字符 3 "
          "字节把文件撑到 101–110KB；100KB 字节阈值对这类语向是编码膨胀误报，不是"
          "粘 HTML。改判据：字节超限再用可见字符数二次判定——正文可见字符 ≤ 4.5 万"
          "判为多字节正常编码放行，仍超限（粘整页 HTML 会远超）照报。"
          "内容阈值取全库正常单语基线（en 3.2 万 / ta·ka 3.5 万）之上留余量。"
          "【REG294 回流 2026-11-25】CNIPA 商标 FAQ 指南 70 问（zh 官方全文 1.7 万字）"
          "逐问成块 79 块，ka/el/bg/ru 等语向可见字符 4.9–6.2 万（与 en 同篇幅，非粘 HTML），"
          "4.5 万阈值仍误报 11 语。超长官方全文型法规合理上沿约 6.2 万；阈值上调至 7 万，"
          "仍远低于自检臂注入的 11 万（粘整页 HTML），保留原检测能力。",
}

# 可见字符内容上限：正常法规 ≤3.5万，超长全文型 ≤6.2万，粘整页 HTML 远超此值
_MAX_MDX_VISIBLE = 70000


def _visible_count(text):
    """正文可见字符数：去空白与 markdown 标记，与 R21 口径一致。"""
    import re
    return len(re.sub(r"[\s\*_`#>\[\]\-\(\)]", "", text or ""))


def run(view, emit):
    if view.total_bytes > MAX_PACKAGE_BYTES:
        emit(RULE, SEVERITY, "-", "包总大小 %.1f MB > 60 MB"
             % (view.total_bytes / 1048576.0))
    for art in view.articles:
        for lg in art.oversized_mdx:
            # 字节超限的语种做内容量二次判定：多字节编码膨胀 ≠ 粘 HTML
            if _visible_count(art.body(lg)) <= _MAX_MDX_VISIBLE:
                continue
            emit(RULE, SEVERITY, art.slug, "%s/%s.mdx 超过 100KB" % (lg, art.slug))


def review(finding, view):
    return finding
