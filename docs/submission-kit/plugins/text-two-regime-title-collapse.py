# -*- coding: utf-8 -*-
"""P191：制度双锚 H2 标题不得把两制度压成「同一词形裸重复」

G-10（海关知识产权备案，2026-12-16）逐语终审实测：zh 母版 b04 标题
「注册和备案，各管一段」把「注册」与「备案」两项不同制度并列；bg 译成
「Регистрация и регистрация, всяка на своя етап」（注册和注册），两个词
都是 registration，读者看不出「备案」这一层——同一章正文 b02/b06 明明用
митническата регистрация（海关注册），标题却自相矛盾。ru/sr/sl 则用
「Регистрация и таможенная регистрация」两词分明，是正解。

反证（全库 166 个洞察包探针）：
  * 裸重复真错 8 处：A-07「别把备案和注册混成一步」af/az/be/hy/ka/sq/sw/ur
    写成「registrasie en registrasie」等，第二词后是数量词/介词虚词；
  * 合法不报 2 处：G-10 es/fr「Registro y registro aduanero」、
    「Enregistrement et enregistrement douanier」，第二个制度词后紧跟
    海关定语（aduanero/douanier），是「注册 + 海关注册」两词分明。

判据口径（warning，存量不追溯，参照 R29）：
  * 母版某 H2 块（^## ）同时含「注册」和「备案」两制度锚；
  * 块数与母版一致才对齐，避免错位误报；
  * 译语同序号 H2 标题命中「两 ≥4 字母相同词裸重复」→ 看第二词后紧跟的
    第一个实义词：若是海关/关税/边境类定语 → 两词分明，跳过；
    否则（虚词/标点/句尾）→ warning。
"""
import re
import unicodedata

RULE = "P191"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "G-10 海关知识产权备案 2026-12-16 终审实测：母版 H2「注册和备案，"
          "各管一段」被 bg 译成「Регистрация и регистрация」（注册和注册），"
          "两制度压成同一词，读者看不出备案层；同篇 b02/b06 正用"
          "митническата регистрация，标题自相矛盾。全库 166 包反证：裸重复"
          "真错 8 处（A-07「别把备案和注册混成一步」af/az/be/hy/ka/sq/sw/ur，"
          "第二词后为数量词/介词虚词），合法两词分明 2 处（G-10 es/fr 的 "
          "registro...aduanero / enregistrement...douanier，第二词后为海关定语）。"
          "故按「母版 H2 含注册+备案双锚 + 译语同序号 H2 两相同词裸重复且"
          "第二词后非海关定语」判 warning，带海关定语的两词分明跳过；"
          "存量已交付稿未逐篇清账，参照 R29 先 warning 不阻断。",
}

_BLOCK = re.compile(r"\n\s*\n")
_H2 = re.compile(r"^\s*##\s+")
# 两 ≥4 字母相同词，中间隔 空格 / 1-3 字母连词 / 逗号
_REPEAT = re.compile(r"\b(\w{4,})\b(?:\s+\w{1,3}\s+|\s*[,،]\s*|\s+)\1\b",
                     re.UNICODE)
# 第二词之后紧跟的第一个实义词（≥3 字母，排除前导空白/逗号）
_QUAL = re.compile(r"[\s,،:]*([^\W\d_]{3,})")
# 第二词后若为「海关/关税/边境」类定语 → 第二个制度词被限定为「海关注册」
# =备案，属两词分明合法。全库反证唯一合法例外族即 G-10 es/fr 海关定语。
# 词根按归一化后子串匹配（覆盖屈折/性数变化）。
_CUSTOMS_QUAL = (
    "aduan", "douan", "custom", "zoll", "gümrük", "gumruk", "dogan",
    "carin", "царин", "mitnic", "митнич", "мытны", "таможен", "vamal",
    "celn", "coln", "tull", "told", "toll", "douane", "τελων", "сабаж",
    "საბაჟო", "جمر", "گمرک", "کسٹم", "सीमाशुल्क", "ศุลกากร",
    "hải quan", "bea cukai", "kastam", "관세", "税関", "税关",
)


def _norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "")
                   if not unicodedata.combining(c)).casefold()


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in _BLOCK.split(art.body(lg) or "") if b.strip()]


def _is_dual(master_block):
    return bool(_H2.match(master_block or "")
                and "注册" in master_block and "备案" in master_block)


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 标题行, 重复词)]，供自检臂直测。"""
    if len(mblocks) != len(tblocks):
        return []
    out = []
    for i, mb in enumerate(mblocks):
        if not _is_dual(mb):
            continue
        tb = tblocks[i] or ""
        if not _H2.match(tb):
            continue
        head = tb.split("\n")[0]
        nb = _norm(head)
        m = _REPEAT.search(nb)
        if not m:
            continue
        # 第二词后紧跟的第一个实义词：海关定语 → 两词分明，跳过
        qm = _QUAL.match(nb[m.end():])
        qual = _norm(qm.group(1)) if qm else None
        if qual and any(root in qual for root in _CUSTOMS_QUAL):
            continue
        out.append((i + 1, head.strip(), m.group(0)))
    return out


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        if master != "zh":
            continue
        mblocks = _blocks(art, master)
        if not any(_is_dual(b) for b in mblocks):
            continue
        langs = getattr(art, "parsed", None) or getattr(art, "langs", [])
        for lg in sorted(langs):
            if lg == master:
                continue
            tblocks = _blocks(art, lg)
            for bi, head, word in evaluate(mblocks, tblocks):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块 H2 标题把「注册/备案」两制度压成同一词形裸重复"
                     "「%s」（标题：%s）——须两词分明，如第二个制度词加海关"
                     "定语或改用异词根" % (bi, word, head[:80]))
