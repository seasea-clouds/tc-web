# -*- coding: utf-8 -*-
"""P08：正文不得出现混文字系统词（同一 token 里拉丁字母与本语字母并存）

多为「英文关键词嵌进译文忘了本地化」的漏改事故，如阿拉伯词中夹拉丁字母。
编号/代码-连字符-本地后缀、大写代号＋本地词尾、单位符号＋格后缀等正当构词
有单独豁免，见 _health 里的三个豁免函数。

v3（REG379 回流，2026-12-05）：SI 微计量记号豁免。官方限量原文
「脱氧雪腐镰刀菌烯醇不得高于 200 μg/kg」的 μ（U+03BC，SI 前缀微）紧邻数字与
拉丁单位字母，`_p08_unit_ok` 的 core 提取把非 ASCII 的 μ 剥离成 `g/kg6`、
匹配不上任何单位核心，`_token_scripts` 遂判该 token 同含 GREEK+LATIN 而误报
混写。本回流在 token 扫描处补一条 SI 微计量记号豁免：数字+可选空格+μ+拉丁
单位首字母（g/m/l/L）即放行，覆盖 μg/μm/μl/μL 及其 `/kg`、`/L` 浓度形态。
豁免精确到形状，不整体放行希腊字母——同行裸 γ/α、非 μ 希腊仍照判；数字位
仍由 P36/P57 独立把守。根治 core 提取须改 SEALED 层 `_health.py`，属维护者
权限，故先在插件层按形状豁免。
"""
import re

from core.consts import _MD_PH
from plugins._lexicon import phrase_block
from plugins._health import (
    _code_hyphen_ok, _p08_affix_ok, _p08_latin_stem_ok, _p08_unit_ok,
    _token_scripts,
)
from plugins._lang import _ATTACH_RE
from plugins._lexicon import latin_allow
from plugins._fmt import fmt_hits

RULE = "P08"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

# SI 微计量记号形状：μ(U+03BC) 后紧跟拉丁 SI 单位首字母(g/m/l/L)，
# 前置数字可有可无（token 化后「200 μg/kg」的 200 常被空白切到上一 token，
# 故 μg 本身即须放行）；μ 后可带 / 构成浓度 μg/kg、μ/L。
# 例：200 μg/kg、μg/kg。6.水果、200μg/kg、75μm、3 μm 膜、1 μL；
# 不放行 0.06 mg/kg、γ能谱、α-烯烃、裸 μ、μx（μ 后非 SI 单位字母）。
_SI_MICRO_RE = re.compile(r"\u03bc/?[gmlL]", re.IGNORECASE)

# 官方物名的化学名前缀：希腊字母后接「连字符＋任意非空白」或「直接接 CJK/假名/
# 谚文」，如 β-lactoglobulin、β-лактоглобулин、β-乳球蛋白、α-烯烃。属正字法，
# 判文字系统前先摘掉。
_GREEK_PREFIX_CHAR_RE = re.compile(
    r"[\u0391-\u03c9](?:-(?=\S)"
    r"|-?[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\uf900-\ufaff])")

# 化学名代号前缀片段（词首或词中）：`L-θειανίνη`、`D-пантотенат`、
# `лактоза-N-тетраоза`、`1H-имидазол`。代号是标识符，不参与文字系统判定。
_CHEM_PREFIX_FRAG_RE = re.compile(r"(?:^|(?<=-))[A-Za-z0-9]{1,3}(?=-)")


def _strip_chem_prefixes(tok):
    """先摘希腊化学前缀，再摘拉丁/数字代号前缀，得到「纯词身」用于判文字系统。"""
    return _GREEK_PREFIX_CHAR_RE.sub("", _CHEM_PREFIX_FRAG_RE.sub("", tok))

RATIONALE = {
    RULE: "v1.16 全量枚举（此前只报首个命中，修一处冒一处）：某语把「准入许可」"
                    "译成「准入lizenz」，同一 token 里西里尔与拉丁并存，读者看到的是"
                    "半译状态；这类漏改在 48 语批量回填时成片出现。v1.14/v1.58/v2.09/"
                    "v2.11 先后补四类正当构词豁免：编号-连字符-本地后缀（S1-ից）、"
                    "大写代号＋本地词尾（SKUها）、单位符号＋格后缀（g/m3-ից）、"
                    "逐字保留学名＋格后缀（tomentosus-ի）——不豁免会把 47 语正确译文"
                    "整片判红。v420（REG47 实测）：官方法定附件名的 `.docx` 后缀"
                    "与本语译名连写在 18 个非拉丁语向被报为混写词；P30 早已按"
                    "`_ATTACH_RE` 剥离同一形态，本判据补复用该机制。后缀必须逐字"
                    "保留、不能靠改稿加空格（会破坏文件名），故按判据口径回流。"
                    "v2（REG349 回流）：波斯语复数/进行/复合词必须用 ZWNJ（U+200C）"
                    "连写（P110），`_token_scripts` 把它算成第二文字系统，8 处合法"
                    "词形被报混写；扫描前剥离 ZWNJ 只用于判据比对，真实正文不变，"
                    "拉丁/西里尔混写照报。"
                    "v3（REG379 回流，2026-12-05）：SAMR 2026 年第 39 号公告正文"
                    "第三十三条限量「脱氧雪腐镰刀菌烯醇不得高于 200 μg/kg」的 μ"
                    "（U+03BC，SI 前缀微）紧邻数字与拉丁单位字母，`_p08_unit_ok` "
                    "的 core 提取把非 ASCII 的 μ 剥离成 `g/kg6`、匹配不上单位核心，"
                    "`_token_scripts` 判该 token 同含 GREEK+LATIN 而误报混写。补 "
                    "SI 微计量记号豁免（数字+可选空格+μ+拉丁单位首字母 g/m/l/L），"
                    "覆盖 μg/μm/μl/μL 及 /kg、/L 浓度形态；同行裸 γ/α、非 μ 希腊"
                    "仍照判（豁免不写宽）。根治 core 提取须改 SEALED 层 `_health.py`，"
                    "属维护者权限，先在插件层按形状豁免。"
                    "v4（REG323 实证，2026-12-05）：NHC 2026 年第 7 号公告正文"
                    "「……不得用于婴幼儿食品，C.I.溶剂紫36等」整行中文无空格、成"
                    "一个 token，β-乳球蛋白的 β（GREEK）与 C.I. 的拉丁字母同 token，"
                    "`_token_scripts` 判 GREEK+LATIN 混写。P56 v1.78 已在同一形状上"
                    "给「希腊字母＋CJK 化学名前缀」豁免，P08 侧按同一形状先把合规前缀"
                    "摘掉再判文字系统；裸 γ/α（后接空格或拉丁）照判、拉丁残留照判"
                    "（豁免不写宽）。v5（REG323 47 语实证，2026-12-05）：v4 只认「β＋"
                    "CJK」，而 47 语译本把 β 前缀逐字保留后接本语词身（β-lactoglobulin、"
                    "β-лактоглобулин、β-लैक्टोग्लोब्युलिन），30 个语向各报 2 处；"
                    "前缀形放宽为「希腊字母＋连字符＋任意非空白」或「直接接 CJK」，"
                    "裸 γ 后接拉丁仍算第二文字系统。"
                    "v6（REG429 回流 2026-12-13）：bn `CNCA-তে`、ka `CNCA-ম` "
                    "是「官方缩写＋本语格后缀」的正字法（同 hy `CNCA-ին`），"
                    "与既有两路豁免都不重合（_CODE_PART_RE 只认 2-3 位代号、"
                    "P08_LOCAL_SUFFIX 按语枚举接不住各语格词尾），20 条 warning "
                    "常驻每篇公告。补缩写格后缀形状豁免：连字符两侧之一为 ≥2 字符"
                    "全大写缩写、另一侧剥标点后 1-2 个非拉丁字母即放行；本语侧"
                    "≥3 字符或含 ASCII 照判、小写拉丁侧照判（豁免不写宽）。",
}


def _si_micro_ok(tok):
    """SI 微计量记号属正字法，不判混写。

    形状：token 中含 μ 且 μ 后紧跟 SI 单位首字母(g/m/l/L)，且 token 里**所有**
    希腊字母都是 μ——这样 μg/kg、μm、μL 放行，而 μgα、αμ 这类「μ 搭真串稿
    希腊字母」的混合词仍判红（豁免不写宽）。
    """
    if not _SI_MICRO_RE.search(tok):
        return False
    return all(ch == "\u03bc" for ch in tok if "\u0370" <= ch <= "\u03ff")


# v6（REG429 回流 2026-12-13）：全大写拉丁缩写形态（≥2 字符，与 core 的
# P08_ACRONYM_RE 同形；_code_hyphen_ok 的 _CODE_PART_RE 只认 2-3 位，
# CNCA 四位进不了）。
_ACRONYM_PART_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")
# 连字符集：ASCII 连字符、希伯来 maqaf、en dash
_HYPHENS = "-\u05be\u2013"


def _acronym_case_suffix_ok(tok):
    """REG429 回流：全大写拉丁缩写 + 连字符 + 1-2 字符本语格后缀（正字法）。

    bn `CNCA-তে`、ka `CNCA-ম` 是「官方缩写＋本语格后缀」，与既有两路
    豁免都不重合：_code_hyphen_ok 的 _CODE_PART_RE 只认 2-3 位代号
    （CNCA 四位不匹配），P08_LOCAL_SUFFIX 按语枚举接不住各语格词尾。
    形状：连字符两侧之一为 ≥2 字符全大写缩写、另一侧剥外围标点后恰为
    1-2 个非拉丁字母 → 放行。不写宽：本语侧 ≥3 字符或含 ASCII 字母数字
    照判；小写拉丁侧照判（真串稿）。
    """
    if not any(h in tok for h in _HYPHENS):
        return False
    parts = [p.strip("()[]{}.,;:!?«»“”‘’") for p in
             re.split(r"[-\u05be\u2013]", tok)]
    parts = [p for p in parts if p]
    if len(parts) != 2:
        return False
    a, b = parts

    def _is_acronym(s):
        return s.isascii() and bool(_ACRONYM_PART_RE.match(s))

    def _is_short_local(s):
        return (1 <= len(s) <= 2
                and not any(ch.isascii() and ch.isalnum() for ch in s)
                and all(not ch.isspace() for ch in s))

    return ((_is_acronym(a) and _is_short_local(b))
            or (_is_acronym(b) and _is_short_local(a)))


def _hits_in_body(body, lg, allow, cores, stems):
    """P08 的 token 扫描（插件 run 与自检臂共用，单一真值）。

    v420/REG47：官方法定附件名（`…套袋技术规范.docx`）整段剥离。P30 的
    `latin_residue` 早已按同一 `_ATTACH_RE` 口径剥离附件名——文件名后缀
    必须逐字保留，本语译名与拉丁后缀连写是文件名形态，不是「半译残留」；
    加空格反而破坏文件名。P08 此前未复用该机制，REG47 实测在 18 个非拉丁
    语向把 `Китай.docx` / `الصين.docx` / `პირობები.docx` 等报为混写词。

    v3/REG379：SI 微计量记号（200 μg/kg）豁免，见模块 docstring。
    """
    bare = re.sub(r"!\[[^\]]*\]\([^)]*\)", _MD_PH, body)
    bare = re.sub(r"\[[^\]]*\]\([^)]*\)", _MD_PH, bare)
    bare = _ATTACH_RE.sub(" ", bare)
    # ZWNJ 是构词符（P110 强制），不是文字系统；判据比对前剥离。
    bare = bare.replace("\u200c", "")
    hits = []
    for i, ln in enumerate(bare.split("\n"), 1):
        for tok in re.findall(r"\S+", ln):
            if "://" in tok or tok.startswith(("http", "/images")):
                continue
            if _si_micro_ok(tok):
                continue
            if _acronym_case_suffix_ok(tok):
                continue                      # v6 缩写＋本语格后缀（CNCA-তে 形）
            if _code_hyphen_ok(tok, allow=allow):
                continue
            if _p08_affix_ok(tok, lg):
                continue
            if _p08_unit_ok(tok, cores):
                continue
            if _p08_latin_stem_ok(tok, stems):
                continue
            sc = _token_scripts(_strip_chem_prefixes(tok))
            others = sc - {"LATIN"}
            if ("LATIN" in sc and others) or len(others) >= 2:
                hits.append((i, "%r" % tok))
    return hits


def run(view, emit):
    cores = {w for w, _m in phrase_block(view, "p08-unit-core").get("*", ())}
    stems = {w for w, _m in phrase_block(view, "p08-latin-stem").get("*", ())}
    for art in view.articles:
        allow = latin_allow(view)
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            hits = _hits_in_body(body, lg, allow, cores, stems)
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "混文字系统词: " + fmt_hits(hits))


