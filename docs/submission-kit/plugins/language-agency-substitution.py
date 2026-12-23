# -*- coding: utf-8 -*-
"""R46：药品监管机构名被「医疗器械局 / 本国同名机构」顶替

REG335（NMPA 2026 年第 97 号）47 语人工审计实证：译语把 NMPA（国家药品监督
管理局）写成
  de `Nationale Verwaltung für Medizinprodukte`（医疗器械局）、
  be `Нацыянальнае ўпраўленне медыцынскіх вырабаў`（医疗器械）、
  tr `Ulusal İlaç ve Tıbbi Cihaz İdaresi`（药品与医疗器械局）、
  vi `Cục Quản lý Dược phẩm và Thiết bị Y tế Quốc gia`、
  th `สำนักงานคณะกรรมการอาหารและยาแห่งชาติ`（泰国 อย. 食药委）、
  id `Badan Pengawas Obat dan Makanan Nasional`（印尼 BPOM）、
  ms `Pihak Berkuasa Perubatan Kebangsaan`（医疗局）、
  da `National Lægemiddelstyrelse`（丹麦本国药监局）、
  no `Nasjonalt legemiddelverk`（挪威本国药监局）。
这些错形字形合法、术语库里是「另一个真实机构」，既有 P08/P72/P78/P84 都
看不见；只有逐语通读或本条才拦得住。数据走 judge-forms（`R46|wrong|<lang>`），
新增语向只加行不改代码。

REG356 收窄（2026-12-02 实测）：vi 第 1/6 块、tr 第 6 块命中的「药品+器械」
串，落在《…意见》/«…» 书名号（及 “ ”、「 」、『 』、‘ ’）译文内部，是
**法规标题引用**，不是发布主体表述，不应判机构名顶替。命中前先排除成对
引号/书名号内部的串。与 R46 的边界：引号/书名号**之外**把 NMPA 写成医疗
器械机关或本国同名机构，仍按本条 error；引号内标题引用不判。
"""
from plugins import _lexicon

RULE = "R46"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": ["de", "be", "tr", "vi", "th", "id", "ms", "da", "no"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG335 逐语审计：9 语把中国药监局写成医疗器械主管机关或本国同名"
          "机构（de/be 医疗器械、tr/vi 药品与器械并列、th 泰国 อย.、id 印尼 "
          "BPOM、ms 医疗局、da/no 本国药监局）。这类替换在读者侧直接改变监管"
          "主体，属实质错译而非文风问题，故判 error。REG356 收窄：命中串若"
          "落在成对引号/书名号（《》«»“”「」『』\"\"‘’）内部，属法规标题"
          "引用而非发布主体表述，排除不判；引号外的机构名顶替仍报 error。"
          " A-07 阶段 5 回流（2026-12-03）：id 把中国海关总署写成印尼海关总署"
          "官方名「Direktorat Jenderal Bea dan Cukai」（真实机构），同属「中国"
          "监管机构被本国同名机构顶替」缺陷族；报错文案泛化为「中国监管机构」，"
          "词表加 id 海关行（judge-forms R46|wrong|id），只加行、判据主体逻辑"
          "不变。v1.1（2026-12-12 全量复检回流）：德语 „…“ 的闭引号与英文开"
          "引号同码点 U+201C，旧实现只把 “ 当开引号入栈、„ 不入表，德语引号"
          "之后栈永不清空，后续命中全被误判为「引号内」跳过（REG306 de 实测"
          "漏报 5 处，假阴性）。改为「栈顶同族即闭引号，否则开引号」消解歧义，"
          "引号表补 „→“；词表与命中口径不变。",
}

_CACHE = None

# 成对引号/书名号：开引号 → 闭引号。标题引用被这些括号包住时，内部串不是
# 发布主体表述（REG356 vi/tr 实测误伤回流）。
# v1.1（2026-12-12）：德语排版 „…“ 的闭引号 U+201C 与英文开引号同码点。旧实现
# 把 “ 一律当开引号 push，„ 又不在表内，德语区之后栈永不清空，后续全部命中被
# 当成「引号内」跳过 —— REG306 de 实测漏报 5 处（第 141/144/145/148 块），
# 属假阴性。改为「栈顶同族即闭引号，否则开引号」的状态机（与 _lang._p63_cross_family
# 同口径）。
_OPEN = {"《": "》", "«": "»", "„": "“", "“": "”", "「": "」", "『": "』",
         "\"": "\"", "‘": "’"}
_CLOSERS = set(_OPEN.values()) | {"“"}


def _inside_quoted(text, start, end):
    """[start, end) 区间是否落在某对成对引号/书名号内部。

    逐字符维护未闭合开引号栈；到达区间起点时栈非空，即被一层标题括号包住。
    闭引号优先按栈顶同族弹出（消解 „…“ 与 “… 的歧义），不成对时弹到匹配层
    （容错，不残留脏栈）。
    """
    stack = []
    for i, ch in enumerate(text):
        if stack and _OPEN.get(stack[-1]) == ch:
            stack.pop()                      # 同族规范闭（含 „…“ 的 “）
        elif ch in _OPEN:
            stack.append(ch)                 # 开引号（“ 无 „ 洞时按开处理）
        elif ch in _CLOSERS:
            while stack:                     # 异族闭：容错弹到匹配层
                if _OPEN.get(stack.pop()) == ch:
                    break
        if i == start:
            return bool(stack)
    return False


def _entries(J):
    global _CACHE
    if _CACHE is None:
        by_lang = {}
        for lang, wrong, right in J.pairs:
            by_lang.setdefault(lang, []).append((wrong, right))
        for lg in by_lang:
            by_lang[lg].sort(key=lambda x: len(x[0]), reverse=True)
        _CACHE = by_lang
    return _CACHE


def run(view, emit):
    J = _lexicon.bind_judge(view, RULE)
    by_lang = _entries(J)
    for art in view.articles:
        for lg in sorted(art.parsed):
            entries = by_lang.get(lg)
            if not entries:
                continue
            for bi, block in enumerate(art.blocks(lg)):
                low = block.casefold()
                for wrong, right in entries:
                    if not wrong:
                        continue
                    needle = wrong.casefold()
                    pos = low.find(needle)
                    while pos != -1:
                        if not _inside_quoted(low, pos, pos + len(needle)):
                            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                                 "第%d块把中国监管机构写成「%s」（应作「%s」）："
                                 "监管主体被替换为医疗器械主管机关、本国同名机构"
                                 "或其他误名"
                                 % (bi + 1, wrong, right))
                        pos = low.find(needle, pos + 1)


