# -*- coding: utf-8 -*-
"""P127：条/章标题序号必须与母版一致、同篇条标题不得重复（error）

REG321（NMPA 2026 年第 50 号公告《药物临床试验质量管理规范（2026 年修订）》）
47 语人工逐语审核实证：bn 译文的 54 个条标题写成「序数词 + ধারা」形，其中
第 34 条之后编号整体错乱——blk39 被写成 চতুর্বিংশ（24）、blk44 与 blk36 都写成
একত্রিশ（31）、blk45 写成 বিরাশি（82）、blk52 写成 একচল্লিশ（41）、blk54 与
blk49 都写成 তেতাল্লিশ（43）。正文内容按母版块位逐块翻译、并未错位，只有标题
上的条号被机械生成时写坏，因此肉眼通读极易滑过：条标题在粗体里、又紧跟正文，
读者默认「标题就是对的」。

机检盲区有两层：
1. 结构类判据只数粗体对数与块数（P02/S 系自检），从不比对粗体里的**编号数值**；
2. bn 这类「序数词 + 名词」语向标题里根本没有数字，任何按数字抽取的判据都
   抽不到东西，也就不会报。

判据（两条独立臂，均以 zh 母版块位为锚）：
* 臂 A「编号比对」：母版块首粗体为「第X章 / 第Y条」（X/Y 为中文数字，支持
  十/百/零组合）时，同块译文粗体标题里若出现整数（ASCII 或本语数字），必须
  等于母版的章号/条号；不等即 error。本语标题里抽不到整数（罗马数字章号、
  纯序数词条号）则跳过——无法比对时宁可不判。
* 臂 B「标题去重」：同一语向在同一篇里，凡对应母版章/条标题的块，其粗体标题
  文本（去空白与标点、小写后）不得重复。重复即 error——这条臂不依赖任何语言
  的数字形，正是 bn 那类「序数词写坏」的通用抓手：编号写坏必然撞车。

射程：只查 regulation 的 body，langs: all。
"""
import re

RULE = "P127"
RULES = [RULE]
PHASE = 61
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG321 47 语人工逐语审核实证：bn 的 54 个条标题写成「序数词 + ধারা」，"
          "第 34 条之后编号整体错乱（blk39 写成 24、blk44/blk36 同写 31、blk45 "
          "写成 82、blk52 写成 41、blk54/blk49 同写 43），而正文按母版块位翻译无误——"
          "即「内容对、标题号错」。既有判据只校验块数与粗体对数，从不比对粗体里的"
          "编号，结构自检与机检双双放行。故本条以 zh 母版块位为锚做两件事：①母版写"
          "「第X章/第Y条」时，同块译文标题里的整数必须等于 X/Y；②同语向同类块标题"
          "文本不得重复（不依赖数字形，专门抓「序数词写坏/复制」这一类）。抽不到整数"
          "的语向（罗马数字章号、纯序数词条号）跳过，宁可漏判不误判。",
}

ZH_HEAD = re.compile(r"^\*\*\s*第([零〇一二三四五六七八九十百]+)([章条])")
HEAD = re.compile(r"^\*\*([^*]+)\*\*")
CN = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
      "六": 6, "七": 7, "八": 8, "九": 9}
ASCII_INT = re.compile(r"[0-9]+")
NATIVE_INT = re.compile(
    "[\u0660-\u0669\u06F0-\u06F9\u0966-\u096F\u09E6-\u09EF\u0A66-\u0A6F"
    "\u0AE6-\u0AEF\u0B66-\u0B6F\u0BE6-\u0BEF\u0C66-\u0C6F\u0CE6-\u0CEF"
    "\u0D66-\u0D6F\u0E50-\u0E59\u0ED0-\u0ED9\u0F20-\u0F29]+")
NATIVE_ZERO = {
    "\u0660": 0x0660, "\u06F0": 0x06F0, "\u0966": 0x0966, "\u09E6": 0x09E6,
    "\u0A66": 0x0A66, "\u0AE6": 0x0AE6, "\u0B66": 0x0B66, "\u0BE6": 0x0BE6,
    "\u0C66": 0x0C66, "\u0CE6": 0x0CE6, "\u0D66": 0x0D66, "\u0E50": 0x0E50,
    "\u0ED0": 0x0ED0, "\u0F20": 0x0F20,
}
NORM_PUNCT = re.compile(r"[\s\u3000.,，。、:：;；\-—_·]+")


def cn2int(s):
    """中文数字 → int，支持 十/百/零 组合（一…九十九、一百零五）。"""
    s = (s or "").strip()
    if not s:
        return None
    total, cur, ok = 0, 0, False
    for ch in s:
        if ch in CN:
            cur = CN[ch]
            ok = True
        elif ch == "十":
            total += (cur or 1) * 10
            cur = 0
            ok = True
        elif ch == "百":
            total += (cur or 1) * 100
            cur = 0
            ok = True
        else:
            return None
    if not ok:
        return None
    return total + cur


def first_int(text):
    """取标题里的整数：优先 ASCII，其次本语数字；罗马数字等不识别。"""
    m = ASCII_INT.search(text)
    if m:
        return int(m.group(0))
    m = NATIVE_INT.search(text)
    if m:
        run = m.group(0)
        base = NATIVE_ZERO.get(run[0])
        if not base:
            return None
        try:
            return int("".join(str(ord(c) - base) for c in run))
        except ValueError:
            return None
    return None


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        zh = art.blocks("zh") or []
        if not zh:
            continue
        expect = {}
        for i, z in enumerate(zh):
            m = ZH_HEAD.match(z)
            if not m:
                continue
            num = cn2int(m.group(1))
            if num is None:
                continue
            expect[i] = (m.group(2), num)
        if not expect:
            continue

        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            bb = art.blocks(lg) or []
            if not bb:
                continue
            seen = {}
            for i in sorted(expect):
                if i >= len(bb):
                    break
                m = HEAD.match(bb[i])
                if not m:
                    continue
                head = m.group(1).strip()
                if not head:
                    continue
                kind, num = expect[i]
                key = NORM_PUNCT.sub("", head).lower()
                if key and key in seen:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块与第%d块的条/章标题完全相同「%s」：同篇标题重复，"
                         "编号错乱实证（母版同位为「第%d%s」）"
                         % (seen[key] + 1, i + 1, head[:30], num, kind))
                else:
                    seen[key] = i

                got = first_int(head)
                if got is None or got == num:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块：母版「第%d%s」对应译文标题编号实得 %d（标题「%s」）"
                     % (i + 1, num, kind, got, head[:40]))


