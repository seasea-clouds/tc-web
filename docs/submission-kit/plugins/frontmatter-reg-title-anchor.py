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
          "并加自检臂防回归。"
          "v6（REG332 回流）：pl 标题 `Ustawa celna Chińskiej Republiki Ludowej` "
          "用形容词屈折形 `Chińskiej`，casefold 后是 `chińskiej`，旧词干 `chin` "
          "被字母 ń 断开而误报缺中国锚点；补公共词干 `chiń`，覆盖 Chiński/"
          "Chińskiej/Chińskim 等全部屈折形，仍不做整类豁免。"
          "v7（REG334 回流）：sr 旧表只收西里尔斜格 `кине/кину/кини` 与拉丁形，"
          "标题写主格 `Кина уводи седам метода…` 反而报缺锚；补 `кина`。"
          "v8（REG370 回流 2026-12-03）：af 标题「Sjina se bestuursmaatreëls」"
          "已含中国锚点，但旧表只有英语借形 china；南非荷兰语「中国」规范拼写"
          "为 Sjina/Sjinese，补公共词干 `sjina`，真缺锚标题照报。"
          "v9（REG374 回流 2026-12-04）：da/no 标题形容词形 `kinesisk`（中国的）"
          "为合法中国锚点，旧表只收名词 `kina` 而误报缺锚；补 `kinesisk`，"
          "自检臂对这两语改注入新词形以覆盖，真缺锚标题照旧报红。"
          "v10（REG388 回流 2026-12-06）：es 标题形容词形 `chino`（中国的）"
          "由名词 `china` 无法子串命中，补入避免误报缺锚。"
          "v11（REG400 回流 2026-12-09）：ca 标题 `Reglament xinès` 用"
          "加泰罗尼亚语形容词 `xinès`（中国的），旧表只有名词 `xina` "
          "而误报缺中国锚点；补公共词干 `xin` 覆盖 xinès/xinesa 等"
          "全部屈折形，真缺锚标题照旧报红。"
          "v12（REG427 RoHS 回流 2026-12-13）：zh 母版豁免——官方中文题名"
          "天然不含「中国」（如「市场监管总局关于调整…的公告」），母版逐字"
          "用官方题名每篇必红属误伤；判据意图是译语读者可辨发布方，母版"
          "中文原生可辨。跳过母版语向，译语照判（不豁免）。"
          "v13（REG442 回流 2026-12-20）：ms 标题「Cina wajibkan…」用马来语规范国名 Cina"
          "（同 id v5 REG317 补 cina 的处理），旧表只收英语借形 china 而误报缺锚；"
          "补 cina，真缺锚标题照旧报红。",
}

# lang -> 本语「中国」词干列表；匹配前统一 casefold，子串包含即命中。
# 词干取屈折词形公共前缀（Китай/Китая/Китаю 共用 кита），避免漏收变格。
# 待办：迁 lexicons（china-anchor）后删除本表，改走 _lexicon.shaped(view)。
_CHINA_FORMS = {
    "en": ["china", "chinese", "prc"],
    "zh": ["中国", "中华"],
    # REG388 回流：西语标题形容词形 `chino`（中国的）——`Reglamento chino ...`
    # 由名词 `china` 无法子串命中，补入避免把已带中国锚点的标题误报缺锚。
    "es": ["china", "chino"],
    "fr": ["chine", "chinois"],
    "de": ["china", "chinesisch"],
    "ja": ["中国", "中华", "中華"],
    "pt": ["china"],
    "ru": ["кита", "кнр"],
    "ar": ["الصين"],
    "ko": ["중국", "중화"],
    "it": ["cina", "cinese"],
    "nl": ["china", "chinese", "chinees"],  # REG430 回流：荷兰语形容词 Chinees 名词形 china 无法子串命中
    "tr": ["çin"],
    "vi": ["trung quốc", "trung hoa"],
    "id": ["tiongkok", "china", "cina"],
    "th": ["จีน"],
    "hi": ["चीन"],
    "pl": ["chin", "chiń", "chrl"],
    "sv": ["kina"],
    "el": ["κίνα"],
    "cs": ["čín"],
    "ro": ["chin", "rpc"],
    "hu": ["kína", "kíná"],
    "fi": ["kiina"],
    # REG374 回流（2026-12-04）：丹麦语/挪威语标题用形容词形
    # `kinesisk`（对应 de `chinesisch`、fr `chinoise`、it `cinese`，v4 已补但漏 da/no），
    # 名词形 `kina` 无法子串命中形容词 `kinesisk`，误报缺中国锚点。
    "da": ["kina", "kinesisk"],
    "no": ["kina", "kinesisk"],
    "uk": ["кита", "кнр"],
    "bg": ["кита", "кнр"],
    "hr": ["kin"],
    "sr": ["kine", "kina", "кине", "кина", "кину", "кита", "кини"],
    "sk": ["čín"],
    "sl": ["kitajs"],
    # REG442 回流 v13：ms 标题用「Cina」指中国（马来语规范国名），旧表只收借形 china 误报缺锚
    "ms": ["china", "cina"],
    "ka": ["ჩინეთ"],
    "he": ["סין"],
    "sw": ["uchina", "china"],
    "bn": ["চীন"],
    # REG400 回流 v11：ca 标题形容词形 `xinès`（中国的）由名词 `xina`
    # 无法子串命中；补公共词干 `xin`，覆盖 xinès/xinesa/xinesos/xineses。
    "ca": ["xina", "xin"],
    "fa": ["چین"],
    "ur": ["چین"],
    "ta": ["சீனா", "சீன"],
    # REG370 回流（2026-12-03）：南非荷兰语「中国」正字法是 Sjina/Sjinese
    # （英语借形 china 不出现在本语标题），补公共词干 `sjina`。
    "af": ["china", "sjina"],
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
        # v12（REG427 RoHS 回流 2026-12-13）：zh 母版标题逐字用官方题名，
        # 而官方中文题名天然不含「中国」（本公告题名即无）——母版每篇必红
        # 属判据误伤；判据意图是「译语读者可辨发布方」，母版（中文原生）
        # 天然可辨。跳过母版语向，译语照判。
        ml = getattr(getattr(art, "pkg", None), "ctx", None)
        ml = getattr(ml, "master_lang", None) or (
            "zh" if "zh" in art.parsed else None)
        for lg in sorted(art.parsed):
            if ml and lg == ml:
                continue
            title = str((art.fm(lg) or {}).get("title") or "")
            if missing_anchor(lg, title):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "法规标题应可辨发布方为中国：标题中未见本语「中国」词形，"
                     "请在标题中补入该语中国锚点")


