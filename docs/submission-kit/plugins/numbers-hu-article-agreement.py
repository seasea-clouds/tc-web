# -*- coding: utf-8 -*-
"""P135：匈牙利语定冠词与条文序号的语音一致（Az/A + 数字）

REG365（《保障措施条例》，2026-12-04）主线程逐语终审实证：hu 全篇 34 条
统一写 `Az 3. cikk`、`Az 4. cikk`……`Az 34. cikk`，而匈牙利语定冠词必须按
**数词的读音**选形：只有以元音开头的数词才用 `az`（1 = egy、5 = öt、
1000–1999 = ezer），其余一律用 `a`（2 = kettő、3 = három、4 = négy、
6–9、10 = tíz、11–19 = tizen-、20–29 = huszon-、30 = harminc、1000 以上
2000 = kétezer……）。上述 34 条里只有第 1 条和第 5 条该用 `Az`，其余 32 条
应为 `A`——一句之内 32 处冠词错误，48 语机检全绿：这类错误不改变任何数字、
不改变任何词形，纯属「冠词与数词读音不匹配」，此前没有任何判据覆盖。

判据只作用于 hu，只认「冠词 + 阿拉伯数字 + 条/章/款/项标记」这一形态
（`Az 3. cikk`、`A 5. §`、`Az 12. bekezdés`），按数词首音节的元音/辅音
判冠词，不判其他语序、不判正文散落数字。
"""
import re

RULE = "P135"
RULES = [RULE]
PHASE = 64
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["hu"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG365（《保障措施条例》2004 修订，2026-12-04）hu 终审回流："
          "34 条条文标记全部写成 `Az N. cikk`，其中 32 条应为 `A N. cikk`——"
          "匈牙利语定冠词按数词读音选形（egy/öt/ezer 等元音开头才用 az）。"
          "存在的 P 系数字判据只比「数字个数 / 数字集合 / 项数 / 编号形状」，"
          "冠词与数词的语音匹配不在任何一条的射程内，48 语机检 0 error 全绿。"
          "本条只作用于 hu 的「冠词 + 数字 + 条章款项标记」，数词首音节用固定"
          "读音表判定，不触碰其他语向、不判正文散落数字，回归面最小。"
          "定级 warning：hu 存量已交付篇目同一形态的冠词错误需按篇回改，"
          "先以 warning 暴露、逐篇清理后再评估升 error。"
          "v2（REG357-cac 回流 2026-12-04）：原实现命中 3 处即 `return`，"
          "该篇 hu 实际有 20 处冠词错误（A 2./3./4./6.–22. cikk），报告只列 3 处，"
          "照报告改完再跑仍红、且第 4 条以后的错根本不出现在清单里——把"
          "「每篇 3 条摘要」误当「全部错误」，终审据此会漏改。改为每篇最多逐条"
          "列出 50 处，超出再补一条合计提示；判定口径不变。",
}

# 冠词 + 条号 + 标记（含粗体包裹形 **3. cikk** 之外的普通形）
_MARK = re.compile(r"\b(Az|A)(\s+)(\d{1,4})\.\s*(cikk|fejezet|bekezd\w*|pont|§)\b")
_MAX_PER_ARTICLE = 50

_UNIT_VOWEL = {1: True, 2: False, 3: False, 4: False, 5: True,
               6: False, 7: False, 8: False, 9: False}


def _vowel_initial(n):
    """匈牙利语数词 n 的首音节是否元音开头（决定 az / a）。"""
    if n <= 0:
        return False
    if n >= 1000:
        th = n // 1000
        if th == 1:
            return True                     # ezer
        return _UNIT_VOWEL.get(th, False)   # kétezer / ötezer ...
    if n >= 100:
        return False                        # száz / kétszáz / háromszáz
    if n >= 20:
        return (n // 10) == 5               # ötven 元音；huszon/harminc 辅音
    if n >= 11:
        return False                        # tizen-
    if n == 10:
        return False                        # tíz
    return _UNIT_VOWEL.get(n, False)


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def run(view, emit):
    for art in view.articles:
        if "hu" not in art.langs:
            continue
        found = []
        for i, blk in enumerate(_blocks(art.body("hu")), 1):
            for m in _MARK.finditer(blk):
                art_word, _, num, kind = m.group(1), m.group(2), m.group(3), m.group(4)
                n = int(num)
                want = "Az" if _vowel_initial(n) else "A"
                if art_word == want:
                    continue
                found.append((i, art_word, num, kind, n, want))
        for i, art_word, num, kind, n, want in found[:_MAX_PER_ARTICLE]:
            emit(RULE, SEVERITY, "hu/%s" % art.slug,
                 "第 %d 块「%s %s. %s」冠词与数词读音不符：%d 读作%s开头，"
                 "应写「%s %s. %s」"
                 % (i, art_word, num, kind, n,
                    "元音" if _vowel_initial(n) else "辅音", want, num, kind))
        if len(found) > _MAX_PER_ARTICLE:
            emit(RULE, SEVERITY, "hu/%s" % art.slug,
                 "另有 %d 处同类冠词错误未逐条列出（每篇逐条上限 %d 条）"
                 % (len(found) - _MAX_PER_ARTICLE, _MAX_PER_ARTICLE))


