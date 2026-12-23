# -*- coding: utf-8 -*-
"""P196：引号内字串的「N 个字」标称与实际字符数不符（CJK 语向）

J-13 实证（2026-12-22 逐语审计）：zh 母版「看到『冻干』两个字就套了零食的口径」，
ja 译稿把引文换成片假名「フリーズドライ」却保留「四文字」，而该词实为 7 个假名；
读者按标称数去找四个字，句子自相矛盾。同类偏差在译语改写引文时高发：引号里的
内容换了、跟着引文的计数词却没改。P 族既有判据只管数字锚（P36/P131）与结构，
不校验「标称字数」这一自指断言，块型/长度/术语全绿。

口径（低误伤优先）：
  * 射程：zh / ja / ko 的正文块（这三种文字用「字/文字/글자」计字是常态）；
    其它语向用 characters/letters 计字时量词与分词复杂，易与「N 个字母的缩写」
    等合法表述混淆，不收。
  * 形状：引号（「」『』“”《》ASCII "）包住的 1–30 字内容，紧随其后（允许
    「の/这/那/此」）出现阿拉伯或中文数字 + 「个/個」+「字/文字/글자」。
  * 判定：引文可见字符数（去首尾空白）≠ 标称数即报；数字解析不了（如「廿余」）
    不判。
  * original 标记块跳过；链接/行内代码先等长掩掉再匹配。
  * warning 级：标称数偶有作者按「词」而非「字」计（如把「饲料添加剂」当四个
    字），须人工回读，不阻断交付。
"""
import re

RULE = "P196"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["zh", "ja", "ko"], "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-22 J-13（宠物食品进口登记证）逐语审计：ja 把母版「『冻干』两个字」"
          "改写成「「フリーズドライ」の四文字」，引文已是 7 个假名，标称仍写四；"
          "P36/P131 只核数字锚的有无、P107 只报近形异写，标称字数与引文长度不符全绿。"
          "同一形状在 zh 母版也真实存在（J-17 zh「『饲料添加剂品种目录』五个字」，"
          "引文实为 9 字，属他篇持有、本线只报不改）。全库 48 语探针：zh/ja/ko 正文"
          "命中 2 处、均为真偏差，零假阳性；故按 warning 上线，只收「引号+数字+计字词」"
          "这一自指断言，不扩大到 characters/letters 计字（量词与分词形状不稳）。",
}

_NUM = "0-9一二三四五六七八九十两廿百"
_PAT = re.compile(
    r"[「『“《\"]([^」』”》\"\n]{1,30})[」』”》\"]\s*(?:の|这|那|此)?\s*"
    r"([%s]{1,4})\s*(?:个|個)?\s*(文字|字|글자)" % _NUM
)
_CN = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
       "六": 6, "七": 7, "八": 8, "九": 9, "十": 10, "廿": 20}


def _to_int(s):
    if s.isdigit():
        return int(s)
    if s in _CN:
        return _CN[s]
    if len(s) == 2 and s[0] == "十" and s[1] in _CN:
        return 10 + _CN[s[1]]
    if len(s) == 2 and s[0] in _CN and s[1] == "十":
        return _CN[s[0]] * 10
    if len(s) == 3 and s[1] == "十":
        return _CN[s[0]] * 10 + _CN[s[2]]
    return None


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), text)
    return text


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            if lg not in ("zh", "ja", "ko"):
                continue
            hits = []
            for bi, blk in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in blk:
                    continue
                mb = _mask(blk)
                for m in _PAT.finditer(mb):
                    quoted = m.group(1).strip()
                    want = _to_int(m.group(2))
                    if want is None:
                        continue
                    got = len(quoted)
                    if got == want:
                        continue
                    hits.append((bi, quoted, want, got, m.group(3)))
            if not hits:
                continue
            parts = ["第%d块「%s」称 %d %s，实为 %d 字符"
                     % (b, q, w, c, g) for b, q, w, g, c in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "%s 引文标称字数与实际不符 %d 处（引文改写后计数词未同步）—— %s%s"
                 % (lg, len(hits), "；".join(parts), more))