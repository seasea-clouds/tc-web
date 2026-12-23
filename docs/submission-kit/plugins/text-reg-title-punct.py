# -*- coding: utf-8 -*-
"""R20：法规译文标题的标点/空格式必须与中文母版一致

以 zh 母版标题的标点类别计数为基准逐类比对；首尾空格、连续空格、末尾标点
单独判。多一个冒号、多一对括号都算不合格。
"""
import re

from core.consts import _REG_PUNCT_GROUPS

RULE = "R20"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter']}

RATIONALE = {
    RULE: "v1.65 用户要求「标题格式一样」：母版「关于进口食品境外生产企业注册的"
                    "公告」翻成 ca 时写成「Anunci sobre el registre d'importadors: "
                    "aliments」，多一个冒号，列表页标题截断处正好在冒号上。v1.68 修两处"
                    "口径——① 基准标题必须在解析循环之前单独取 zh（循环内读 parsed['zh'] "
                    "恒空，标点对照从未生效）；② 词内撇号与词内连字符属正字法（ca/fr 的 "
                    "d'importadors、hu 的 élelmiszer-előállítók），按标点计数会把正确译文"
                    "判红，两侧都是字母数字的 ' ’ - 跳过。REG229 阶段 3 回流："
                    "母版标题含《中华人民共和国海关进出口化妆品检验检疫监督"
          "管理办法》2 个 book 类标点，47 语译文按本语正字法用引号/不加书名号，"
          "book 类 0≠2 致 46 条 error。书名号是本地化标点（zh《》、ja/ko「」、"
          "拉丁语 \"\"/«»），强制逐语计数一致无意义；跳过 book 类比对，其余类照旧。"
                    "REG334（2026-11-30，NMPA 105 号公告）回流：ar 按本语正字法用"
                    " ，(U+060C)、ja 用 、(U+3001)，core 的 comma 类只收 `,，`，两侧"
                    "比对 0≠1 报 error——译文越规范越红。本版在标点画像前把本语逗号"
                    "归一为 ASCII 逗号（zh 基准同归一），阈值与类别不变。"
                    "v1.66（2026-12-12 全量复检回流）：母版标题含顿号「、」时跳过"
                    " comma 类比对。顿号是并列枚举标记，译语用连词（und/et/y/و）或"
                    "本语分隔符表达并列属正当词法选择；全量复检 290 条 R20 中 282 条"
                    "来自 6 个含「、」的母版标题 × 47 语（译文零逗号、连词并列），"
                    "语义无损。母版无顿号时仍逐类比对，多切一刀照拦。",
}

_ORTHO = "'\u2019-"
# 母版顿号：并列枚举标记，不进逗号数比对（v1.66）
_ENUM = "\u3001"

# 各语正字法逗号：阿拉伯 ،(U+060C) / 日文 、(U+3001) / 阿拉伯千分位 ٬(U+066C)
# / 小型逗号 ﹐(U+FE50)。core 的 comma 类只收 `,，`，不归一就会把
# 「译文用了本语规范逗号」判成「少一个逗号」（REG334 ar/ja 实证）。
_LOCALE_COMMA = "\u060c\u3001\u066c\ufe50"


def _norm_comma(text):
    """把本语正字法逗号归一为 ASCII 逗号，只用于标点画像。"""
    for ch in _LOCALE_COMMA:
        text = text.replace(ch, ",")
    return text


def _is_abbrev_dot(text, i):
    """点是否属本语年份序数/缩写词，而不是句读。

    REG319 回流：本语年份与缩写自带的点不是句读——bg `(изменение 2020 г.)`
    的 `г.`、hu `(2020. évi módosítás)` 的年份序数点，都是本语标题的强制写法，
    计进 stop 类就与母版（0 个）对不上而判 error。判据：点紧跟数字（年份序数），
    或紧跟单字母缩写词（`г.` / `Nr.` / `No.`）。标题末尾的句点由
    `_title_errors` 单独拦，不受此豁免影响。
    """
    prev = text[i - 1]
    if prev.isdigit():
        return True
    return bool(prev.isalpha() and (i < 2 or not text[i - 2].isalpha()))


def _punct_profile(text):
    """把标题里的标点按类别计数；词内撇号/连字符属正字法，不计入。"""
    prof = {}
    text = _norm_comma(text)
    for name, chars in _REG_PUNCT_GROUPS:
        n = 0
        for i, ch in enumerate(text):
            if ch not in chars:
                continue
            if ch in _ORTHO and 0 < i < len(text) - 1 \
                    and text[i - 1].isalnum() and text[i + 1].isalnum():
                continue
            if ch == "." and i > 0 and _is_abbrev_dot(text, i):
                continue
            n += 1
        if n:
            prof[name] = n
    return prof


def _title_errors(title, base_title):
    errs = []
    if title != title.strip():
        errs.append("标题首尾不得有空格")
    if re.search(r"\s{2,}", title):
        errs.append("标题不得出现连续空格")
    if "\n" in title or "\t" in title:
        errs.append("标题不得含换行/制表符")
    if title.strip() and title.strip()[-1] in ".。;；,，:：、" + _LOCALE_COMMA:
        errs.append("标题末尾不得有标点（当前以 %r 结尾）" % title.strip()[-1])
    if base_title:
        base = _punct_profile(base_title)
        cur = _punct_profile(title.strip())
        for name in sorted(set(base) | set(cur)):
            # book 类（书名号《》〈〉「」『』）按语种本地化：zh 用《》、ja/ko 用「」、
            # 拉丁语用引号 ""/«» 或不加书名号。强制逐语计数一致会逼出不自然译法
            # （REG229 母版标题含《办法》，47 语无一种用 book 类标点，46 条假红）。
            # 书名号本地化差异属正当异形，跳过该类比对；其余标点类照旧逐类校验。
            if name == "book":
                continue
            # v1.66（2026-12-12 全量复检回流）：母版用顿号「、」并列时跳过 comma 类。
            # 顿号是**并列枚举**标记，各语可用逗号、连词（und/et/y/و）或本语分隔符
            # 表达，把并列标记机械化计进逗号数等于把词法选择判成标点错误。实测 290
            # 条 R20 里 282 条来自 6 个含「、」的母版标题（如「关于防止乍得小反刍兽疫、
            # 牛传染性胸膜肺炎传入我国的公告」）× 47 语，译文全部零逗号用连词，语义
            # 无损。母版无顿号时仍照旧比对（「多切一刀」仍拦）。
            if name == "comma" and _ENUM in base_title:
                continue
            b, c = base.get(name, 0), cur.get(name, 0)
            if b != c:
                errs.append(
                    "标题标点与中文母版不一致：%s 类 母版 %d 个 / 译文 %d 个"
                    "（母版 %r）" % (name, b, c, base_title[:40]))
    return errs


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        # 基准恒取 zh 母版；缺 zh 时只判形态（与历史口径一致：单语法规无标点对照面）
        base_title = str((art.fm("zh") or {}).get("title") or "")
        for lg in sorted(art.parsed):
            title = str((art.fm(lg) or {}).get("title") or "")
            for msg in _title_errors(title, base_title if lg != "zh" else ""):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)


