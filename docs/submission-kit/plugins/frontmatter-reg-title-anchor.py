# -*- coding: utf-8 -*-
"""R27：法规标题须可辨发布方为中国（本语「中国」锚点词形在场）

REG284 实测：id/vi/ms/bn/hi/ne 六语标题既无 GACC 也无中国锚点，读者读完不知道
法规归属哪国。机检可判的子集：标题必须命中该语的「中国」词形之一。
"""
RULE = "R27"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
# 校准为 warning：存量已交付法规标题与官方样例普遍未带锚点，硬 error 会全库
# 误伤；新篇据此提示人工复核。待存量清账后再升级为 error（见 RATIONALE 待办）。
SEVERITY = "warning"
ENABLED = True

# 判据真实射程：只看法规线 frontmatter.title；博客线不判。
COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "2026-11-25 REG284 47 语题录回流：en/ja/ar/ko 定稿标题分别为 "
          "`China's Inspection and Quarantine Measures…`、`中国の輸入化粧品…`、"
          "`إجراءات الصين…`、`중국의 수출입…`，而 id/vi/ms/bn/hi/ne 六语原稿标题"
          "既无机构缩写也无中国锚点，读者无法判断法规由哪国发布。机检可判子集：标题"
          "必须命中该语「中国」词形之一。词形表目前以插件内常量表实现（A9：plugins "
          "只经 _lexicon.py 访问词表）；后续应迁入 glossary.db 的 lexicons 表"
          "（id=china-anchor，key=语向，target=词形），增补语向不必改代码。"
          "存量校准：早期已交付法规标题与官方样例标题普遍未带锚点，框架层没有"
          "「已交付」状态位可供插件区分，故本条先按 warning 提示人工复核，不按 error "
          "阻断；待存量标题补齐锚点后再升级 error。未入表语向（表内缺省）本条跳过，"
          "不误报。v2（REG305 回流）：sr 标题 `… у Кини` 为「在中国」前置格、"
          "ta 标题 `சீன …` 为形容词形，原词干表只收北极格/名词形，误报缺锚点；"
          "补 `кини`/`சீன`，两语标题均含中国锚点。"
          "v3（REG298 回流）：ka 标题 `… ჩინეთში` 为「在中国」位格，旧词干"
          " `ჩინეთი`（主格）无法子串命中；改用公共词干 `ჩინეთ`，覆盖主格与"
          "位格，避免把已带中国锚点的标题误报为缺锚。"
          "v4（REG309 回流）：14 语标题用「中国」的合法变体——全称缩写 КНР/PRC/ChRL/RPC、"
          "形容词形 chinesisch/chinoise/cinese/Chinese、全称词干 中華/중화/Trung Hoa——"
          "旧词干表只收名词原形（china/кита/中国/중국/trung quốc），逐一误报缺锚；"
          "按语向补缩写与屈折词干，仍不做整类豁免，缺锚标题照旧报红。"
          "v5（REG317 回流）：id 标题 `… Republik Rakyat Cina` 用印尼语 "
          "`Cina` 指中国，旧词干表只有 `tiongkok`/`china`，误报缺锚；补 `cina`，"
          "并加自检臂防回归。",
}

# lang -> 本语「中国」词干列表；匹配前统一 casefold，子串包含即命中。
# 词干取屈折词形公共前缀（Китай/Китая/Китаю 共用 кита），避免漏收变格。
# 待办：迁 lexicons（china-anchor）后删除本表，改走 _lexicon.shaped(view)。
_CHINA_FORMS = {
    "en": ["china", "chinese", "prc"],
    "zh": ["中国", "中华"],
    "es": ["china"],
    "fr": ["chine", "chinois"],
    "de": ["china", "chinesisch"],
    "ja": ["中国", "中华", "中華"],
    "pt": ["china"],
    "ru": ["кита", "кнр"],
    "ar": ["الصين"],
    "ko": ["중국", "중화"],
    "it": ["cina", "cinese"],
    "nl": ["china", "chinese"],
    "tr": ["çin"],
    "vi": ["trung quốc", "trung hoa"],
    "id": ["tiongkok", "china", "cina"],
    "th": ["จีน"],
    "hi": ["चीन"],
    "pl": ["chin", "chrl"],
    "sv": ["kina"],
    "el": ["κίνα"],
    "cs": ["čín"],
    "ro": ["chin", "rpc"],
    "hu": ["kína", "kíná"],
    "fi": ["kiina"],
    "da": ["kina"],
    "no": ["kina"],
    "uk": ["кита", "кнр"],
    "bg": ["кита", "кнр"],
    "hr": ["kin"],
    "sr": ["kine", "kina", "кине", "кину", "кита", "кини"],
    "sk": ["čín"],
    "sl": ["kitajs"],
    "ms": ["china"],
    "ka": ["ჩინეთ"],
    "he": ["סין"],
    "sw": ["uchina", "china"],
    "bn": ["চীন"],
    "ca": ["xina"],
    "fa": ["چین"],
    "ur": ["چین"],
    "ta": ["சீனா", "சீன"],
    "af": ["china"],
    "sq": ["kinë", "kina"],
    "az": ["çin"],
    "hy": ["չինաստան"],
    "be": ["кіта", "кнр"],
    "ne": ["चीन"],
    "si": ["චීනය", "චීන"],
}


def missing_anchor(lang, title):
    """标题缺中国锚点返回 True；语向未入表或标题命中锚点返回 False。"""
    forms = _CHINA_FORMS.get(lang)
    if not forms:
        return False
    low = title.casefold()
    return not any(f.casefold() in low for f in forms)


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            title = str((art.fm(lg) or {}).get("title") or "")
            if missing_anchor(lg, title):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "法规标题应可辨发布方为中国：标题中未见本语「中国」词形，"
                     "请在标题中补入该语中国锚点")


def review(finding, view):
    return finding
