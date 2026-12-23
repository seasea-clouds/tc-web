# -*- coding: utf-8 -*-
"""R61：承接段（续段）重复上一条条号

REG357-cac 实证：第八条之后有两段承接段（「符合前款规定条件的…」「…超出网络平台
个人信息处理规则范围的…」），第十条之后有四段承接段。这些段在 zh 母版里**不带条号**，
但译者在承接段开头又写了一次「第八条 / Article 8 / Члан 8」，于是同一篇里相邻两块
条号相同。块数、块型、条号连续性判据全都看不出（块型仍是 PARA、条号仍 1…22 连续），
只有「相邻两块条号相同」这一条能抓。
"""
import re

RULE = "R61"
RULES = [RULE]
PHASE = 60
CATEGORY = "structure"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "v5（REG382 回流）：母版章标题加粗为 `**第一章**总则` 后，旧 `_is_zh_heading` 用 `strip()` 匹配 `^第…章`，`**` 前缀使其失配；译语 `Chapter 1 / Глава 1 / 第1章` 被解析为条号 1，与紧随 `Article 1` 判相邻同号，37 语假红。改用 `_head()` 先剥加粗标记再匹配，加粗与否一律跳过；真承接段重抄条号仍报红。v4（REG364 回流）：**同条分款**是合法体例——母版把「第二十九条第一款」「第二十九条第二款」"
          "写成两个相邻块（条号同为 29），译语照体例写 Article 29, paragraph 1 / paragraph 2 后，"
          "旧判据只比条号数字，25 语全数假红。修正为**母版对齐**：本块条号与上一块相同，"
          "仅当母版同块无条号、或母版同块条号不等于本判据解析值时报红——REG357 场景"
          "（母版承接段无条号、译语重抄上一块条号）仍报，母版本身就是同条分块则不报。"
          "母版条号用 `_zh_art_num` 解析中文「第X条」，不再依赖译语侧词表。"
          "v3（REG366 回流）：母版章/节标题（第一章/第二节）的序号不是条号，译语写成 Chapter 1 后不得与紧随的 Article 1 判相邻同号；按 zh 母版同序号块跳过。"
          "REG357-cac 立规：zh 母版的承接段（第八条后 2 段、第十条后 4 段）不带条号，"
          "译文在承接段开头重抄上一块条号后，全篇条号变成 8,8,…,10,10,…，而条号连续性、"
          "块型、块数与 zh 的对比全部照旧通过——机检此前对这类「结构对、体例错」无感。"
          "本方只抓**相邻两块条号相同**这一必要条件，不猜各语条号该写成什么形（形归术语库），"
          "所以不会与条号体例判据重复。"
          "v2（REG367 回流）：四位年份 2026/2027 的前三位被旧 `\\d{1,3}` 截成「第202条」，"
          "ja 第3/5/27 块分别以「本公告は2027年」「公告2026年第167号」「本公告は2027年」"
          "起首，三块同号误报。数字后加 `(?!\\d)` 要求完整数字面，属条号形态误判的通用修正。"
          "v6（存量体检 2026-12-21）：条号起首必须是条/章/节标签词——旧 `_MARK_RE` 把任意"
          "「字母词+数字」起首都当条号，日期块（Den 1. September / Od 1. března / От 1 януари）、"
          "附件/分类号（Anhang 1 / Annex 1 / الملحق 1 / الفئة 1）与量词短语（これら2項目）"
          "被解析成第 1/2 条，相邻两块同号即误报。新增 `_LABEL_WORDS` 白名单（条/章/节"
          "标签词 46 语常见词形，未登记词形不判以避误伤），非标签前缀一律返回 None。"
          "REG104 78、REG283 42、REG352 21、REG86 9、REG272 1 共 151 条假红清零；"
          "真承接段重抄条号（Article 8 块前再起 Article 8）仍报红。",
}

# 条号起首：短前缀词 + 可选空白 + 1–3 位数字；或「1 §」式
# REG367 回流：`\d{1,3}` 会把年份 2026/2027 的前三位截成「第202条」，
# ja「本公告は2027年1月1日施行」「公告2026年第167号」被误报相邻同号。
# 加 `(?!\d)` 要求数字完整结束，年份四位整体不再是条号候选。
_MARK_RE = re.compile(
    r"^(?P<pre>[^\d\s*_]{1,12})(?P<sep>[ \u00A0\u3000]?)(?P<num>\d{1,3})(?!\d)")
_SEC_RE = re.compile(r"^(?P<num>\d{1,3})(?!\d)\s*§")

# 解析口径：art.parsed 的语向集合里一定有 zh，这里只用于确认母版存在。
_MAX_SPAN = 400          # 只在校异时给出块号，不做位置猜测


def _head(block):
    if not block:
        return ""
    h = block.lstrip().lstrip("*_ \u3000\t")
    if not h or h.startswith("#") or h.startswith("<!--"):
        return ""
    return h


# v6（存量体检 2026-12-21）：条目起首标签词白名单（46 语常见条/章/节词形）
_LABEL_WORDS = {
    "article", "art", "artikel", "artículo", "articulo", "articolo", "artigo",
    "articol", "articolul", "artykuł", "artykul", "chapter", "chapitre",
    "capítulo", "capitolo", "capitol", "kapitel", "kapittel", "hoofdstuk",
    "kapitola", "kapitoly", "rozdział", "rozdzial", "fejezet", "глава",
    "розділ", "раздзел", "κεφάλαιο", "bölüm", "bolum", "fəsil", "fesil",
    "kapitull", "თავი", "գլուխ", "פרק", "باب", "فصل", "статья", "стаття",
    "артыкул", "член", "члан", "član", "člen", "čl", "článek", "článok",
    "cikk", "cikkely", "madde", "maddə", "neni", "հոդված", "მუხლი", "סעיף",
    "المادة", "مادة", "مادہ", "آرٹیکل", "अनुच्छेद", "धारा", "ধারা",
    "পরিচ্ছেদ", "பிரிவு", "වගන්තිය", "มาตรา", "điều", "dieu", "제", "第",
    "ст", "чл",
}


def _is_label_head(pre):
    p = pre.strip("*_ \u3000\t").casefold()
    p = re.sub(r"[.\s]+$", "", p)
    if not p:
        return False
    return any(p == w or p.startswith(w) for w in _LABEL_WORDS)


def _num(head):
    m = _SEC_RE.match(head)
    if m:
        return int(m.group("num"))
    m = _MARK_RE.match(head)
    if not m:
        return None
    if not m.group("pre").isalpha():
        # 「（1）」「[2]」这类是项号，不是条号
        return None
    if not _is_label_head(m.group("pre")):
        # v6：非条/章/节标签词（Den/Od/От/Anhang/Annex/الفئة/これら…）不判条号
        return None
    return int(m.group("num"))


# REG366 回流：母版章/节标题（第一章/第二节）的序号不是条号；译语把章标题
# 写成 Chapter 1 / Глава 1 后，旧实现把它当条号与紧随的 Article 1 比同号。
_ZH_HEADING = re.compile(r"^第[一二三四五六七八九十百]+[章节]")

# REG364 回流：母版条号是中文「第X条」，旧 `_num` 只认 ASCII 数字，母版侧永远
# 解析不出条号，于是「同条分款（第二十九条第一款/第二款）」无法与「承接段重抄
# 上一块条号」区分。补中文数字条号解析，供母版对齐使用。
_ZH_ART = re.compile(r"^第(?P<cn>[一二三四五六七八九十百零〇两]+)条")
_CN_DIGIT = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _cn_int(s):
    """中文数字转整数（1–999）：支持十/百位与「一百二十六」式。"""
    total, cur = 0, 0
    百 = False
    for ch in s:
        if ch in _CN_DIGIT:
            cur = _CN_DIGIT[ch]
        elif ch == "十":
            cur = (cur or 1) * 10
            total += cur
            cur = 0
        elif ch == "百":
            total += (cur or 1) * 100
            cur = 0
            百 = True
        else:
            return None
    total += cur
    return total or (100 if 百 else None)


def _zh_art_num(head):
    m = _ZH_ART.match(head)
    if not m:
        return None
    return _cn_int(m.group("cn"))


def _is_zh_heading(master_blocks, idx):
    # v5（REG382 回流）：母版章标题统一加粗为 `**第一章**总则` 后，`strip()` 会保留
    # 开头 `**`，使 `^第…章` 失配；译语 `Chapter 1 / Глава 1 / 第1章` 被 _num 解析成
    # 条号 1，与紧随的 `Article 1` 判相邻同号，37 语假红。改用 `_head()` 先剥
    # 加粗/空白前缀再匹配，母版章标题无论加粗与否一律跳过条号链。
    return 0 <= idx < len(master_blocks) and bool(
        _ZH_HEADING.match(_head(master_blocks[idx])))


def _master_num(master_blocks, idx):
    if not (0 <= idx < len(master_blocks)):
        return None
    h = _head(master_blocks[idx])
    if not h:
        return None
    n = _zh_art_num(h)
    if n is not None:
        return n
    return _num(h)


def _should_report(num, prev, master_num, master_prev):
    """相邻两块条号相同是否算缺陷。

    REG364 回流口径：判据要判的是「译语把母版无条号的承接段写成了上一块条号」，
    所以合法性依据必须是**母版自身是否把同一条写成相邻两块**（母版 i-1 与 i 条号
    都等于本块条号），而不是「母版本块条号等于译语解析值」。后者会把「译语把
    条1 块改写成条2 起首、与自己后面的条2 同号」误放行。
    """
    if prev is None or num != prev:
        return False
    if (master_num is not None and master_prev is not None
            and master_num == master_prev == num):
        # 母版本身就是同条分款（第二十九条第一款/第二款）→ 合法体例
        return False
    return True


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg)
            master = art.blocks("zh")
            prev = None
            prev_at = 0
            mprev = None
            for i, b in enumerate(blocks):
                mn = _master_num(master, i)
                n = _num(_head(b))
                if n is None or _is_zh_heading(master, i):
                    prev = None
                    mprev = mn
                    continue
                if _should_report(n, prev, mn, mprev):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块与第%d块起首条号相同（均为第%d条）：承接段重复上一条条号"
                         % (prev_at + 1, i + 1, n))
                prev = n
                prev_at = i
                mprev = mn

