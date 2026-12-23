# -*- coding: utf-8 -*-
"""P114：正文不得出现相邻重复短语（2–3 个词整体被复制一遍）。

与 P10 的分界：P10 只比较**单个**相邻重复词（the the / и и）。
REG319《专利法》实测：vi 译本把「发明专利」写成 `bằng sáng chế sáng chế`
（全文 24 处），重复单元是两词术语——P10 的词对比较落在 `chế|sáng` 上，
永远不等，整篇 PASS 放过，48 语机检 0 error / 0 warning 全绿出稿。

判定口径（写窄以控误报）：
  ① 只比 2 词与 3 词的整段（4 词以上长句复制由 P17 句级重复兜底）；
  ② 两段之间必须是**一个空格**——中间夹标点的是句界/列举，不是复制；
  ③ 段内也必须是单空格相接（排除换行、软换行、列表符拼接）；
  ④ 段内任一 token 命中功能词表即放行（`moja kwa moja kwa`、`punct cu punct`、
     `riga per riga` 这类「A + 介词 + A」是重叠/逐格习语，不是复制）；
  ⑤ 段内 token 全在功能词表内放行——短词的判断交给功能词层而不是长度层：
     越南语 `hồ sơ`、`sáng chế` 这类两三个字母的**内容**词整体复制必须抓得到。

SEVERITY 取 warning 而非 error：语料里真复制与习语同形（`de la de la
anterior` 西语合法句法），判红会误伤存量正式稿；warning 保证「能看见」，
由逐篇人工裁定改不改。REG319 本篇 45 语实测为 0 命中。
"""
import re

from core.consts import _MD_PH
from core.textutil import _line_of

RULE = "P114"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG319（2026-12-01，《专利法》2020 修正）人工审核回流：vi 译本 "
          "`bằng sáng chế sáng chế` 24 处、`kiểm tra kiểm tra` / `quy định Quy định` "
          "一类两词整段复制，P10 只看单相邻词，全语机检 PASS 0/0 出稿。"
          "全库 14586 份 mdx 探针：不设功能词放行时 212 个形状命中，其中 "
          "`moja kwa moja kwa`(34)、`punct cu punct cu`(7)、`riga per riga per`(2) "
          "都是「A+介词+A」习语；加功能词层后本域剩 0 命中。档位取 warning："
          "西语 `de la de la anterior`（依赖前一项的）是合法句法，判红会误伤。",
}

# 功能词表：段内出现即放行。覆盖本域拉丁/西里尔/希腊/亚美尼亚/格鲁吉亚/
# 阿拉伯-波斯-乌尔都的主要介词与连词（只收「夹在重复单元中间」会出现的短词）。
_FUNC = frozenset("""
a an the of to in on at by for with from and or as is are be been
de la el los las un una y o a en con por para que del al se su sus es son
le les du des et ou à au aux dans pour par sur une un est sont ce cette
di e a da in con per su il lo la i gli le è sono
de het een van en op te voor met is zijn af die dat
og og i på for med til er det den et eller
och i på för med till är det den
ja ja on ja se ei tai
a o e para com por de em no na os as do da dos das
și în la cu pe de din care
i w z na do od po za przez jest są
a v na se s ve k o u pro
kwa ya wa za ze la cha vya katika kwenye hadi kutoka ni
aan və ve ile و یا plus més плюс üstəgəl
и в на с по за из от до не что как для при
та й у з і на до від що як для при
και σε με για από το η οι τα που
և ի և ու որ համար
და არ არის ეს ის
في من على إلى عن مع أن أو هذا التي
در به از با که را و این آن
میں سے کا کی کے اور ہے ہیں پر
ב של על את עם כי הוא היא
""".split())

# 判据层临时放行层：{语向: {成段词形}}；只收**已实证**的合法重复。
# REG370 回流（2026-12-03）：vi《对外投资管理办法》里「Nhà đầu tư đầu tư vào
# khoản đầu tư…」被判相邻重复短语——`Nhà đầu tư`（投资者）的尾段 `đầu tư` 与
# 谓语 `đầu tư`（投资）首尾相接，属跨词同形、语义不同（主体名 + 动作），
# 一篇 4 处全为该形状。只放行 `đầu tư đầu tư` 这一成段词形；同语真复制
# （`hồ sơ hồ sơ`）仍报红。
_PLUGIN_PHRASE_OK = {"vi": {"đầu tư đầu tư"}}

_WORD = re.compile(r"[^\W\d_][^\W\d_'’\-]*(?:['’\-][^\W\d_]+)*", re.UNICODE)


def _phrases(text):
    """返回 [(偏移, 重复形状, n)]；按 ①②③④⑤ 口径过滤。"""
    toks = [(m.start(), m.end(), m.group(0)) for m in _WORD.finditer(text)]
    low = [t[2] for t in toks]
    out = []
    for n in (2, 3):
        for k in range(len(toks) - 2 * n + 1):
            span = low[k:k + n]
            if span != low[k + n:k + 2 * n]:
                continue
            if text[toks[k + n - 1][1]:toks[k + n][0]] != " ":
                continue
            if any(text[toks[j][1]:toks[j + 1][0]] != " "
                   for j in range(k, k + n - 1)):
                continue
            if any(text[toks[j][1]:toks[j + 1][0]] != " "
                   for j in range(k + n, k + 2 * n - 1)):
                continue
            if any(t.casefold() in _FUNC for t in span):
                continue
            out.append((toks[k][0], " ".join(t for t in low[k:k + 2 * n]), n))
    return out


def _whitelisted(lang, shape):
    return shape.casefold() in _PLUGIN_PHRASE_OK.get(lang, ())


def _fmt(hits, cap=6):
    items = ["L%s %s" % (ln, sh) for ln, sh in hits[:cap]]
    more = "" if len(hits) <= cap else " 等 %d 处" % len(hits)
    return "；".join(items) + more


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)", _MD_PH, body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)", _MD_PH, bare)
            hits = []
            for off, shape, _n in _phrases(bare):
                if _whitelisted(lg, shape):
                    continue
                hits.append((_line_of(bare, off), "%r" % shape))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "出现相邻重复短语（整段复制）: " + _fmt(hits)
                 + "（删去重复的一段，保留一次）")


