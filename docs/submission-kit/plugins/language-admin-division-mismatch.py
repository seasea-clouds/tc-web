# -*- coding: utf-8 -*-
"""R47：中国行政区划层级被换成本国层级词（省→县/州/私人区域/首都）

REG335 逐语审计实证：
  ro `județeană`（罗马尼亚县）译「省级」、hu `megyei`（匈牙利州）译「省级」、
  be `абласное ўпраўленне`（州级）译「省级药监局」、
  he `עיר בירה`（首都）译「直辖市」、
  sw `eneo binafsi`（私人区域）译「自治区」。
行政区划词是「读者按本国地图理解」的锚，错一级就是错一国管辖范围；字形
合法、模板句完整，旧判据全绿。数据走 judge-forms（`R47|wrong|<lang>`）。

REG311（食品安全法实施条例）暴露本判据的第二类缺陷：**本国层级词往往是
「县级」的正解**。ro 一部法规里「县级以上人民政府」出现 23 处，全部应写
`județean`，裸词形匹配把这 23 处正译整片判红——与 README 已记录的 P84
「全局禁用串无法区分团体标准/行业标准」同一缺陷族。

修法第一轮：**按母版同块条件化**。judge-forms 追加 `R47|src|<lang>` 行登记该错形
对应的中文触发词（ro/hu/be=`省`、he=`直辖市`、sw=`自治区`）；某语向一旦登记
`src`，该语向的 wrong 词形只在同序号母版块含该中文层级词时才判红。
未登记 `src` 的语向维持原无条件行为，不削弱既有防护。zh 因此进入本判据的
射程（它是判据读取的对齐源，不是被判的译语目标）。

REG337（食品安全法）暴露第三类缺陷：**同一母版块里「省级以上」与「县级以上」
并存**。块级条件化只要见块内有「省」就把同块所有 `megyei` 判红，但 hu 已用
`tartományi/tartományok/tartományt` 正译了「省」，`megyei` 对应的是「县」，
5 块全部假红。改为**同块计数对齐**：母版触发词出现次数 M 若已被译语正形词干
出现次数 R 覆盖（R ≥ M），则错形只能对应另一层级，放行；R < M 才报红。
词干取 right 去掉末 2 字符以兼容屈折（`tartományi` → `tartomán`，覆盖
`tartományok/tartományt`）。段落数不一致时无需对齐段落，计数在块级即可。
"""
from plugins import _lexicon

RULE = "R47"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程：ro/hu/be/he/sw 是被判译语，zh 是条件化读取的对齐源。
COVERAGE = {"langs": ["ro", "hu", "be", "he", "sw", "zh"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG335 逐语审计：ro/hu/be 用本国县级/州级词译「省级」，he 把「直辖市」"
          "译成「首都」，sw 把「自治区」译成「私人区域」。这类错误落在机构全称"
          "与管辖范围上，读者无法据此定位中国层级，故判 error。"
          "REG311 回流（食品安全法实施条例，48 语）：ro 稿 23 处 `județean` 全部"
          "对应母版「县级」，是正译却被裸词形匹配整片判红——本国层级词同时是"
          "「县级」的合法对应词，只看译语文身无法区分「省级误用」与「县级正用」。"
          "已按缺陷族改为**母版同块条件化**：`R47|src|<lang>` 登记该错形的中文触发词"
          "（ro/hu/be=省、he=直辖市、sw=自治区），登记后仅当同序号母版块含该词才判红；"
          "未登记的语向保持原无条件行为。通用口径：凡本国行政/机构层级词在中文另一"
          "层级下是正解的判据，必须回读母版同块定性，禁止只按译语裸词形判红。"
          "REG337 回流（食品安全法，173 块）：同块「省级以上」与「县级以上」并存时，"
          "块级条件化把已正译的 5 处 hu `megyei` 全部误判。升级为**母版同块计数对齐**："
          "母版触发词次数 M 被译语正形词干次数 R 覆盖（R≥M）即放行，R<M 才报红；"
          "正形词干取 right 去末 2 字符以兼容屈折。通用口径：块内多层级并存时，"
          "不能只看触发词是否出现，必须比较正负两形与母版各层级的出现次数。",
}

_CACHE = None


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


def _stem(word):
    """取正形词干，兼容屈折形（tartományi -> tartomán）。"""
    w = word.casefold()
    return w[:max(4, len(w) - 2)]


def run(view, emit):
    J = _lexicon.bind_judge(view, RULE)
    by_lang = _entries(J)
    src = J.judge("src")          # {lang: [中文触发词]}
    for art in view.articles:
        try:
            zhb = art.blocks("zh")
        except Exception:                       # noqa: BLE001 - 无 zh 侧时退回无条件
            zhb = []
        for lg in sorted(art.parsed):
            entries = by_lang.get(lg)
            if not entries:
                continue
            trig = src.get(lg) or []
            for bi, block in enumerate(art.blocks(lg)):
                zh = zhb[bi] if bi < len(zhb) else None
                if trig and zh is not None:
                    # 母版块缺失时不放宽，退回无条件判红
                    if not any(w in zh for w in trig):
                        continue
                low = block.casefold()
                for wrong, right in entries:
                    if not wrong or wrong.casefold() not in low:
                        continue
                    if trig and zh is not None:
                        # 同块多层级：触发词已被正形覆盖，错形只能对应另一层级。
                        want = sum(zh.count(w) for w in trig)
                        good = low.count(_stem(right))
                        if good >= want:
                            continue
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "%s第%d块行政区划层级错：「%s」应作「%s」"
                         "（中国省/自治区/直辖市不得换成本国县、州、首都等层级）"
                         % ("母版同块含触发词；" if trig else "母版无 src 登记；",
                            bi + 1, wrong, right))


