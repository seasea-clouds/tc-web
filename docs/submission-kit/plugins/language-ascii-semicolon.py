# -*- coding: utf-8 -*-
"""P149：印地/孟加拉/尼泊尔/亚美尼亚语正文不得用 ASCII 分号分句

REG396（《中医药传统知识保护条例》，2026-12-08）子智能体译文实测：hi/bn/ne
初稿各 11 处、hy 若干处把母版的分句号照抄成 ASCII `;`——这几种文字的分句符
是本语标点（hi/bn/ne 用 `।` 收句、`;` 在正文里根本不出现；hy 用 `՝`），
ASCII `;` 是把英文/中文母版的标点直接搬过来。机检全绿：P42 只管 hy 的 ASCII
句点，P34 只管全角标点，**ASCII 分号没有任何判据覆盖**。

口径：
  * 射程：hi / bn / ne / hy，regulation 与 insight 的 body；
  * 掩码：链接、图片、`&…;` 实体、时间 `12:30` 一类不判；
  * 命中：`;` 后接空白或行尾，且前一字符不是数字（`1;2` 属编号分隔，不判）；
  * 报 error：ASCII 分号在这四种文字里没有正字法地位。

v1.1（人工终审回流 2026-12-09：报点粒度——按块聚合明细）
旧口径每语只 emit 一条总数（「N 处」），无块号、无上下文；REG371/REG355/REG364
修复时单语最多 39 处，编写者只能另写脚本按空行切块、复刻掩码逐处定位。
v1.1 按 `art.blocks(lg)`（与全库切块口径一致，frontmatter 不计）逐块聚合：
报点列出「第 N 块 M 处：首处上下文摘录（命中前后各 20 字符）」，最多列 4 块，
其余以「等共 N 块」收尾；总处数保留在句首。掩码为等长替换（空格填充），
块内命中位置可直接映射回原始文本取上下文，不改变判定面（命中总数与旧口径
逐字一致）。
"""
import re

RULE = "P149"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": ["hi", "bn", "ne", "hy"], "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-08 REG396 逐语终审回流：hi/bn/ne 初稿各 11 处、hy 若干处用"
          " ASCII `;` 分句，而 hi/bn/ne 的分句符是 `।`、hy 是 `՝`；P42 只判 hy 的"
          " ASCII 句点，P34 只判全角标点，ASCII 分号此前无判据。本条按语向白名单"
          "命中 `;`（排除链接、实体、数字编号间隔），报 error。"
          "v1.1（人工终审回流 2026-12-09）：报点从「总数」升级为按块聚合明细——"
          "「第 N 块 M 处：上下文摘录」（blocks() 口径，frontmatter 不计，最多列"
          " 4 块）；REG371/355/364 实证单语最多 39 处时只报总数无法逐处定位，"
          "编写者被迫复刻掩码自查。判定面不变（命中集合逐字一致），只改输出层。",
}

_LANGS = ("hi", "bn", "ne", "hy")
_SEMI = re.compile(r"(?<=[^\d\s;])[;](?=\s|$)")


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"&[a-zA-Z]+;|&#\d+;", lambda m: " " * len(m.group(0)), text)
    return text


def _ctx(blk, m):
    """命中位置前后各 20 字符摘录（单行化）。"""
    a, b = max(0, m.start() - 20), min(len(blk), m.end() + 20)
    return blk[a:b].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        for lg in _LANGS:
            if lg not in art.langs:
                continue
            # v1.1：总数与明细同口径——逐块累计，original 标记块（原文引用，
            # 不属译语文）彻底不计，避免「共 N 处」与块明细求和不一致。
            per = []
            n = 0
            for bi, blk in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in blk:
                    continue
                mb = _mask(blk)
                hits = list(_SEMI.finditer(mb))
                if not hits:
                    continue
                n += len(hits)
                per.append((bi, len(hits), _ctx(blk, hits[0])))
            if not n:
                continue
            parts = ["第%d块 %d 处：…%s…" % (b, c, x) for b, c, x in per[:4]]
            more = "；等共 %d 块" % len(per) if len(per) > 4 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "正文出现 ASCII 分号 `;` 共 %d 处（本语分句不用 `;`："
                 "hi/bn/ne 用 `।`，hy 用 `՝`）—— %s%s"
                 % (n, "；".join(parts), more))
