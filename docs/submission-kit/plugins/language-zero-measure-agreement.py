# -*- coding: utf-8 -*-
"""P164：数词短语里的定冠词必须与中心名词的性数一致

中文母版的「零次到现场／到办事现场次数为零」译进罗曼语时，常被写成
「定冠词 + 零 + 计量名词」。罗曼语**允许**「冠词＋数词＋名词」
（pt `as duas visitas`、es `las dos visitas`、it `le due visite`），
所以不能判「有冠词即错」——真错是**冠词与中心名词性数不一致**：
写 `o zero idas` 时冠词沿用了「o zero」（零，阳性单数名词）的性数，
而 `idas` 是阴性复数；`lo zero accessi` 则是单数冠词配复数名词。

判据三重约束（须同时成立才报）：
  ① 零词前是**定冠词**（介词 `de/di/van` 不算，`de cero visitas` 合法）；
  ② 零词后**紧跟**计量名词（次数／到访／行程类闭集，不含形容词与动词，
     所以 `leer el cero como ausencia` 这类「零」作宾语的合法句不在射程）；
  ③ 冠词与名词的（性, 数）不自洽。通性冠词（nl `de`）只校验数。
"""
import re

from plugins._fmt import fmt_hits

RULE = "P164"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": ["es", "ca", "fr", "it", "pt", "nl"], "zones": ['body']}

# 性/数记号：m 阳性、f 阴性、n 中性、c 通性；s 单数、p 复数
_M, _F, _N, _C = "m", "f", "n", "c"
_S, _P = "s", "p"
_ZH = {(_M, _S): "阳性单数", (_M, _P): "阳性复数",
       (_F, _S): "阴性单数", (_F, _P): "阴性复数",
       (_N, _S): "中性单数", (_C, _P): "通性复数"}

# 语向 -> (零词正则, {定冠词: (性, 数)}, {计量名词: (性, 数)})
# 名词闭集刻意只收「次数／到访／行程」这一族：中文原始表述就是「到现场次数为零」，
# 换成别的名词就不是本判据要拦的误译，宁可漏报不误报。
_SPEC = {
    "es": (r"cero",
           {"el": (_M, _S), "la": (_F, _S), "los": (_M, _P), "las": (_F, _P),
            "del": (_M, _S), "al": (_M, _S)},
           {"visitas": (_F, _P), "viajes": (_M, _P), "desplazamientos": (_M, _P),
            "gestiones": (_F, _P), "idas": (_F, _P), "trayectos": (_M, _P)}),
    "ca": (r"zero",
           {"el": (_M, _S), "la": (_F, _S), "els": (_M, _P), "les": (_F, _P),
            "del": (_M, _S), "dels": (_M, _P), "al": (_M, _S), "als": (_M, _P)},
           {"visites": (_F, _P), "viatges": (_M, _P), "desplaçaments": (_M, _P),
            "gestions": (_F, _P), "anades": (_F, _P)}),
    "fr": (r"z[ée]ro",
           {"le": (_M, _S), "la": (_F, _S), "les": (_M, _P),
            "du": (_M, _S), "au": (_M, _S)},
           {"déplacements": (_M, _P), "visites": (_F, _P), "trajets": (_M, _P),
            "voyages": (_M, _P)}),
    "it": (r"zero",
           {"lo": (_M, _S), "la": (_F, _S), "il": (_M, _S), "i": (_M, _P),
            "gli": (_M, _P), "le": (_F, _P), "dello": (_M, _S), "della": (_F, _S),
            "del": (_M, _S), "dei": (_M, _P), "degli": (_M, _P),
            "delle": (_F, _P), "allo": (_M, _S), "alla": (_F, _S),
            "ai": (_M, _P), "agli": (_M, _P), "alle": (_F, _P)},
           {"accessi": (_M, _P), "visite": (_F, _P), "spostamenti": (_M, _P),
            "viaggi": (_M, _P)}),
    "pt": (r"zero",
           {"o": (_M, _S), "a": (_F, _S), "os": (_M, _P), "as": (_F, _P),
            "do": (_M, _S), "da": (_F, _S), "dos": (_M, _P), "das": (_F, _P),
            "ao": (_M, _S), "à": (_F, _S)},
           {"idas": (_F, _P), "visitas": (_F, _P), "deslocações": (_F, _P),
            "viagens": (_F, _P), "deslocamentos": (_M, _P)}),
    "nl": (r"nul",
           {"de": (_C, _P), "het": (_N, _S)},
           {"loketbezoeken": (_C, _P), "bezoeken": (_C, _P), "ritten": (_C, _P),
            "reizen": (_C, _P)}),
}


def _compile(spec):
    zero, arts, nouns = spec
    a = "|".join(sorted((re.escape(x) for x in arts), key=len, reverse=True))
    n = "|".join(sorted((re.escape(x) for x in nouns), key=len, reverse=True))
    return re.compile(r"(?<![\w-])(%s)\s+%s\s+(%s)(?![\w-])" % (a, zero, n),
                      re.IGNORECASE)


_RX = {lg: _compile(spec) for lg, spec in _SPEC.items()}


def _mismatch(lg, text):
    """返回 [(行号, 命中串, 说明)]；只收冠词与名词性数不自洽的命中。"""
    _zero, arts, nouns = _SPEC[lg]
    out = []
    for m in _RX[lg].finditer(text):
        art = m.group(1).lower()
        noun = m.group(2).lower()
        ag, an = arts[art]
        ng, nn = nouns[noun]
        if an == nn and (ag == _C or ag == ng):
            continue                       # 配合正确：le due visite / as zero visitas
        ln = text.count("\n", 0, m.start()) + 1
        out.append((ln, m.group(0).strip(),
                    "%s 是%s，%s 是%s"
                    % (art, _ZH.get((ag, an), "?"), noun, _ZH.get((ng, nn), "?"))))
    return out


RATIONALE = {
    RULE: "v1.0 实测（E-07 阶段 4 直读，2026-12-12）：母版「零次到现场」在 7 个"
          "带冠词语向里被译成「定冠词 + 零 + 计量名词」，其中 es `El cero visitas`"
          "（2 处）、ca `El zero visites`（2 处）、pt `O zero idas`（2 处）、"
          "it `Lo zero accessi`（2 处）冠词沿用了「零」作阳性/中性单数名词的性数，"
          "与中心名词（阴性复数 visitas/idas、阳性复数 accessi）不自洽；"
          "同篇还有 fr `Le zéro déplacement`、nl `De nul loketbezoeken`、el "
          "`Το μηδέν επισκέψεις` 三处同族走形（前两处冠词本身配合，"
          "属语序/搭配层，本判据不收；el 的「το μηδέν + 属格复数」是另一套合法"
          "构造，为避免误伤存量 D-11 不收）。"
          "存量探针：全库 2177 个 mdx 命中 0 条，D-11 存量稿的合法 "
          "`as zero visitas`（阴性复数冠词）正确放行；官方尺基线同样为 0，"
          "故本判据只对新增稿件出声，不触存量。",
}


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg not in _SPEC:
                continue
            hits = _mismatch(lg, art.body(lg) or "")
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "「零＋计量名词」短语的定冠词与名词性数不一致"
                     "（应用性数相符的冠词，或去掉冠词）："
                     + fmt_hits([(ln, "%r（%s）" % (w, why))
                                 for ln, w, why in hits]))
