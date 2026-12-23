# -*- coding: utf-8 -*-
"""P142：概念锚块内的「既定语顶替」（REG381 回流）

法规译文的语义错误有一类形态：语法通顺、结构对齐、字数正常、全部 P 族与
ST 族判据皆绿，只有「这个概念在本语里被换成了另一制度的既定语」这一件事
错了。REG381（集成电路布图设计保护条例）实测三族：

  ① 「非自愿许可」→ 本语专利法的「强制许可」既定语（ru принудительная
     лицензия、uk примусова ліцензія、pl licencja przymusowa、sv
     tvångslicens、fi pakkolisenssi、tr zorunlu lisans、en compulsory
     licence …）。中国条例刻意用「非自愿许可」区别于专利法「强制许可」，
     适用范围限于公共目的非商业使用或垄断行为补救；换成强制许可会误导
     读者的制度预期，而句法完全合法。
  ② 「非法人组织」→「无根据组织/未整合组织」（hr neosnovana
     organizacija、el μη ενσωματωμένος οργανισμός、sl neorganizirana
     združba）。词形合法、语法通顺，只有制度概念错位。
  ③ 「集成电路」→「积分化合物」（hy ինտեգրալային միացություն，全篇含
     标题）。这是数学术语，句法无误。

## 判据口径
对每个概念登记 (zh 锚, {语向: [既定语形...]})：
  1) 母版（zh）正文按块切分，取**所有**含 zh 锚的块；母版不含该锚 → 本篇
     不涉及该概念，零输出（不报「锚点找不到」）；
  2) 译文同序号块（块数不一致时按序号取到即用，越界跳过）命中该语向任一
     既定语形 → 报 **warning**；
  3) 命中按「概念 × 语向」聚合成一条，附块号与命中词形。

为什么是 warning 不是 error：既定语在**别的法规**（专利法、著作权法）里
可能就是正解，本条的射程靠「zh 同块含锚」门控；warning 档不阻断交付，
新篇命中须逐语直读回读 zh 原文定性（KEEP / REVERT）。
"""
from __future__ import annotations

import re

RULE = "P142"
RULES = [RULE]
PHASE = 30
CATEGORY = "glossary"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG381（集成电路布图设计保护条例，2026-12-07）回流：46 语逐篇直读"
          "抓到 3 族「既定语顶替」——非自愿许可被落成本语专利法强制许可"
          "（ru/uk/pl/sv/da/no/fi/tr/ar/en 等 20 余语）、非法人组织被落成"
          "「无根据组织/未整合组织」（hr/el/sl）、集成电路被落成「积分化合物」"
          "（hy 全篇含标题）。三族的共同点：词形合法、句法通顺、块数对齐，"
          "P 族（数字/结构/标点）与 ST 族全绿，只有制度概念错位，机检盲区。"
          "判据以 zh 锚块门控（母版不含锚即零输出），命中报 warning——"
          "既定语在专利法/著作权法语境可能是正解，不阻断交付，但必须逐语"
          "直读定性。",
}

# (zh 锚, {语向: [本语「另一制度的既定语」词形]})
CONCEPTS = [
    ("非自愿许可", {
        "en": ["compulsory licence", "compulsory license"],
        "de": ["Zwangslizenz"],
        "fr": ["licence obligatoire"],
        "es": ["licencia obligatoria"],
        "pt": ["licença obrigatória"],
        "it": ["licenza obbligatoria"],
        "ca": ["llicència obligatòria"],
        "nl": ["dwanglicentie"],
        "sv": ["tvångslicens"],
        "da": ["tvangslicens"],
        "no": ["tvangslisens"],
        "fi": ["pakkolisenssi"],
        "is": ["nauðungarleyfi"],
        "pl": ["licencja przymusowa"],
        "cs": ["nucená licence"],
        "sk": ["nútená licencia"],
        "sl": ["prisilna licenca"],
        "hr": ["prisilna licencija"],
        "sr": ["принудна лиценца"],
        "bs": ["prisilna licenca"],
        "ro": ["licență obligatorie"],
        "hu": ["kényszerengedély"],
        "el": ["υποχρεωτική άδεια"],
        "ru": ["принудительная лицензия"],
        "uk": ["примусова ліцензія"],
        "be": ["прымусовая ліцэнзія"],
        "bg": ["принудителна лицензия"],
        "tr": ["zorunlu lisans"],
        "az": ["məcburi lisenziya"],
        "kk": ["мәжбүрлеп берілетін лицензия"],
        "ar": ["الترخيص الإجباري", "ترخيص إجباري"],
        "fa": ["مجوز اجباری", "پروانه اجباری"],
        "he": ["רישיון כפוי"],
        "hi": ["अनिवार्य लाइसेंस"],
        "bn": ["বাধ্যতামূলক লাইসেন্স"],
        "ne": ["अनिवार्य इजाजतपत्र"],
        "si": ["බලහත්කාර බලපත්‍රය"],
        "ta": ["கட்டாய உரிமம்"],
        "ur": ["لازمی لائسنس"],
        "id": ["lisensi wajib"],
        "ms": ["lesen wajib"],
        "vi": ["giấy phép bắt buộc"],
        "th": ["สิทธิอนุญาตแบบบังคับ", "ใบอนุญาตแบบบังคับ"],
        "ja": ["強制実施許諾", "強制ライセンス"],
        "ko": ["강제실시권", "강제 라이선스"],
        "sw": ["leseni ya lazima"],
        "af": ["dwanglisensie"],
        "ka": ["იძულებითი ლიცენზია"],
        "hy": ["հարկադիր լիցենզիա"],
    }),
    ("非法人组织", {
        "hr": ["neosnovana organizacija"],
        "el": ["μη ενσωματωμένος οργανισμός"],
        "sl": ["neorganizirana združba"],
    }),
    ("集成电路", {
        "hy": ["ինտեգրալային միացություն"],
    }),
]

_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip())
            if b.strip()]


def _hit(form, text):
    """CJK 词形按子串；其余按词边界（避免 port ⊂ import 类自碰）。"""
    if _CJK.search(form):
        return form.casefold() in text.casefold()
    pat = r"(?<!\w)%s(?!\w)" % re.escape(form)
    return re.search(pat, text, re.I) is not None


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        zb = _blocks(art.body(ml))
        if not zb:
            continue
        for anchor, table in CONCEPTS:
            idxs = [i for i, b in enumerate(zb) if anchor in b]
            if not idxs:
                continue
            for lg in art.langs:
                if lg == ml:
                    continue
                forms = table.get(lg)
                if not forms:
                    continue
                lb = _blocks(art.body(lg))
                hits = []
                for i in idxs:
                    if i >= len(lb):
                        continue
                    one = [f for f in forms if _hit(f, lb[i])]
                    if one:
                        hits.append((i + 1, one[0]))
                if not hits:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "概念「%s」在第%s块被本语另一制度的既定语顶替：命中 %s"
                     "（共 %d 块）——须逐语直读回读 zh 原文定性（该词在"
                     "专利法/著作权法语境可能是正解）"
                     % (anchor, ",".join(str(n) for n, _ in hits[:6]),
                        " / ".join(f for _, f in hits[:2]), len(hits)))


