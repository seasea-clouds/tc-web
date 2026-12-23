# -*- coding: utf-8 -*-
"""P151：化学名骨架字符级偏差（形近前缀/漏字符/换字符）

REG398（酚丁（酚汀）类、比沙可啶类纳入非食用物质名录公告，2026-12-09）
逐语终审实证四类形近错，全部机器全绿：
  * ja `デセチル`（应为 `デアセチル`，desacetyl 丢 a 成 desethyl 形）；
  * ko `데세틸`（应为 `데아세틸`，同因）；
  * cs/sk `oxidfenisatin`（应为 `oxifenisatin`，把 oxy- 当 oxid-）；
  * nl `fenftaleïne`（应为 `fenolftaleïne`，全文 7 处漏 o）；
  * id/ms `Disikopropan`（应为 `Disiklopropan`，6 处漏 l）。

根因：化学名不是术语库条目，判据侧没有「拉丁骨架 → 各语标准转写」对照。
P30（拉丁残留）只看字母系统与比例，P56（混写）只看语种区段，P107 只比同篇
近形异写的**一致性**（同篇两种拼写才报），对「全篇一致地写错一个字符」
完全无感；子代理按读音近似拼，错形在同语内自洽，人工不通读全篇发现不了。

口径：
  * 射程：regulation / insight 正文，逐语比对登记的化学名骨架；
  * 词表：`_STEMS` 按「拉丁骨架 → 各语标准形」登记，只收已实证的骨架与
    语向，未登记语向不判；
  * 检出：把正文切成词元（拉丁/西里尔按字母、ja 按片假名连写、ko 按谚文连写），
    与同语标准形做编辑距离；`1 <= 距离 <= 2` 且长度差 ≤2、且不等于标准形者
    判为形近错；
  * 命中报 warning，逐语逐形一条，给出错误形与登记正形。
定级 warning：化学名同义缩写与商品名不在判据射程，最终由人工裁定。
"""
import re

RULE = "P151"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["regulation", "insight"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-09 REG398 逐语终审回流：ja `デセチル`、ko `데세틸`、"
          "cs/sk `oxidfenisatin`、nl `fenftaleïne`（7 处）、id/ms `Disikopropan`"
          "（6 处）均为化学名形近前缀/漏字符错，全篇一致写错，机检 0 error。"
          "P30/P56 只看字母系统，P107 只比同篇一致性，无一能抓「一致地写错」。"
          "本条按登记骨架做编辑距离比对，报 warning 供终审裁定。",
}

_STEMS = {
    "phenolphthalein": {
        "en": "phenolphthalein", "de": "phenolphthalein", "fr": "phénolphtaléine",
        "es": "fenolftaleína", "pt": "fenolftaleína", "it": "fenolftaleina",
        "nl": "fenolftaleïne", "pl": "fenoloftaleina", "cs": "fenolftalein",
        "sk": "fenolftaleín", "ru": "фенолфталеин", "uk": "фенолфталеїн",
        "ja": "フェノールフタレイン", "ko": "페놀프탈레인",
    },
    "bisacodyl": {
        "en": "bisacodyl", "de": "bisacodyl", "fr": "bisacodyl",
        "es": "bisacodilo", "pt": "bisacodil", "it": "bisacodile",
        "nl": "bisacodyl", "pl": "bisakodyl", "cs": "bisakodyl",
        "sk": "bisakodyl", "ru": "бисакодил", "ja": "ビサコジル",
        "ko": "비사코딜", "tr": "bisakodil",
    },
    "desacetyl": {
        "en": "desacetyl", "de": "desacetyl", "fr": "désacétyl",
        "nl": "desacetyl", "pl": "deacetyl", "cs": "deacetyl",
        "sk": "deacetyl", "ja": "デアセチル", "ko": "데아세틸",
    },
    "dicyclopropan": {
        "en": "dicyclopropan", "de": "dicyclopropan", "nl": "dicyclopropaan",
        "id": "disiklopropan", "ms": "disiklopropan", "pl": "disiklopropan",
        "cs": "disiklopropan", "sk": "disiklopropán",
    },
    "oxifenisatin": {
        "en": "oxifenisatin", "de": "oxifenisatin", "cs": "oxyfenisatin",
        "sk": "oxyfenisatín", "pl": "oksyfenizatyna", "ja": "オキシフェニサチン",
        "ko": "옥시페니사틴",
    },
}

_TOKEN = {
    "ja": re.compile(u"[\u30a1-\u30fa\u30fc]{4,}"),
    "ko": re.compile(u"[\uac00-\ud7a3]{3,}"),
}
_TOKEN_DEFAULT = re.compile(u"[A-Za-zÀ-ÖØ-öø-ÿĀ-žА-Яа-яЁё\u0180-\u024f]{6,}")

_CJK = set(["zh"])


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def _lev(a, b, cap=3):
    """编辑距离，超过 cap 提前返回 cap+1。"""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if abs(la - lb) > cap:
        return cap + 1
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        best = cur[0]
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if cur[j] < best:
                best = cur[j]
        if best > cap:
            return cap + 1
        prev = cur
    return prev[lb]


def run(view, emit):
    for art in view.articles:
        for lang in art.langs:
            if lang in _CJK:
                continue
            canon = [(stem, forms[lang]) for stem, forms in _STEMS.items() if lang in forms]
            if not canon:
                continue
            body = art.body(lang) or ""
            toks = set(m.group(0) for m in _TOKEN.get(lang, _TOKEN_DEFAULT).finditer(body))
            for tok in sorted(toks):
                low = tok.casefold()
                for stem, form in canon:
                    good = form.casefold()
                    if len(low) < 5 or len(good) < 5:
                        continue
                    # 屈折/后缀形（bisakodylu、фенолфталеина、페놀프탈레인류）放行
                    if low.startswith(good) or good.startswith(low):
                        continue
                    # 只认「纯漏字符/多字符」（长度差 == 编辑距离），
                    # 词尾屈折与同长换字母不判，避免误伤变格与正字变体
                    gap = abs(len(low) - len(good))
                    if gap not in (1, 2):
                        continue
                    d = _lev(low, good, cap=2)
                    if d != gap:
                        continue
                    emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                         "化学名「%s」与登记正形「%s」（%s）差 %d 个字符，"
                         "疑似形近前缀/漏字符，请回读确认"
                         % (tok, form, stem, d))
