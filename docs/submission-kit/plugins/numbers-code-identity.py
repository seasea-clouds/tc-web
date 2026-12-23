# -*- coding: utf-8 -*-
"""P36：标识型数字（监管代码 / 税号 / 文号 / 限值 / 中文金额展开值）逐块存活

母版块里的编码与 ≥3 位数字必须原样出现在各语同一块。P 族只管结构、L 族只管
全篇相似度，「结构全对、把 1210 写成 1021」此前无人拦。

四档：缺号 error；与母版近形（等长差一位 / 差一个数量级）的「多出」error；
母版该块有数字时其余多出按 warning（可能是译者补的年份/汇率）；
母版该块**无**数字时，官方全文块（marker 之后）多出「母版全篇存在的 3 位纯数字」
按 warning（官方措辞不得增删，多为补锚时误做全文替换所致）。
3 位纯数字 + 母版全篇存在 = 公告号/代码/条款号类标识，多插必是事故；
年份（4 位）、小数（含点）均不在射程，避免本地化误报。

v2.x（REG301 回流）：补「中文金额数词展开值」折叠。母版写「一千元以上一万元
以下罚款」，译语按站方口径写西文 `1000 / 10000`，原判据只把中文汉字数词经
`_CN_ORD_RE` 折进条号、未折金额，导致 47 语同一块全报「多出母版没有的数字
1000/10000」。现把 `(中文数词)元` 折进 want/known：金额原样存活不报，
金额写错（缺失/近形）仍报 error。RATIONALE 原声明「万·亿展开值不在射程」
只落在 miss 侧，本次补齐 extra 侧，与声明一致。

REG311 回流：块首条号与后续千分位分组被空格折叠粘连成假巨数时，按「条号==母版
第N条 + 块内首个数字 + 尾串在 want」三条硬条件拆回；金额写错仍报缺号。
"""
import re

from core.textutil import _block_kind, _near_num, cn_number_to_int, id_numbers, wan_face_groups
from core.consts import (_CN_ORD_RE, ORIGINAL_MARKER,
                        local_unit_faces)  # v2.30 上移（REG344 建议二）

# REG308：中文汉字年份（含 ○/〇 圆字）折成 4 位阿拉伯年份。
# 母版发布说明写「二○○三年八月十八日」，各语按本语惯例写 2003；
# cn_number_to_int 不认 ○，原判据折不出 2003，把译语 2003 判成「与 2004
# 近形多出」。按「改判据不改稿」把中文年份折进 want/known，与 REG305
# localized_date_years 同族。
_CN_YEAR_RE = re.compile(r"([〇○零一二三四五六七八九]{4})\s*年")

# REGF08 回流（2026-12-17，ra-write-2）：韩语「천/만/억」既是数量单位也是普通
# 词首（천연꿀＝天然蜂蜜、만약＝如果）。单位词后紧跟谚文字母时是粘连词首，
# 不是数量单位；只在 unit_faces_guarded 里掩掉这类粘连，local_unit_faces
# 本身行为不变（其他语向与既有断言不受影响）。
_KO_GLUED_UNIT_RE = re.compile(r"(?:천|만|억)(?=[가-힣])")
# 「1만원 / 3만위안 / 5천달러」这类单位词后接货币/量词仍是真数量单位，不掩。
_KO_UNIT_TAIL_OK = ("원", "위안", "달러", "유로", "엔", "개", "명", "건", "톤")
_CN_YEAR_DIGIT = {
    "〇": 0, "○": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}


# REG308 回流说明见 cn_year_fold 上方注释。年份折叠只影响 want/extra 判定，
# 不削弱写错年份的防线（写错 2005 仍因 want 含 2003 而报近形多出）。
def cn_year_fold(block):
    out = set()
    for m in _CN_YEAR_RE.finditer(block):
        try:
            val = int("".join(str(_CN_YEAR_DIGIT[c]) for c in m.group(1)))
        except KeyError:
            continue
        if 1900 <= val <= 2100:
            out.add(str(val))
    return out

# v2.20（FEEDBACK 2026-12 回流）：缺锚报错若缺的是日期分量，附补法提示——
# 日期锚必须写成「本语完整日期形」（月份用本语名），勿加 ISO 数字括注凑锚
# （那会触发 P69）。母版日期形两种：ISO（2026-09-28）与中文形（2026年9月28日）；
# 母版块含日期且 miss 值与日期数字有交集才提示，普通编号/代码缺锚不受影响。
_DATE_ANCHOR_RE = re.compile(
    r"\d{4}\s*[-./]\s*\d{1,2}\s*[-./]\s*\d{1,2}|\d{4}年\d{1,2}月\d{1,2}日")

_DATE_NUM_RE = re.compile(r"\d+")


def date_hint(block, miss):
    """母版块含日期形且 miss 与日期数字有交集 → 返回补法提示串，否则空串。"""
    nums = set()
    for m in _DATE_ANCHOR_RE.finditer(block or ""):
        nums.update(_DATE_NUM_RE.findall(m.group(0)))
    if nums and nums & set(miss):
        return ("；若缺的是日期锚：请写本语完整日期形（月份用本语名），"
                "勿加 ISO 数字括注，否则触发 P69")
    return ""


RULE = "P36"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.23 起在监管代码篇目上实测：母版「1210 保税电商」「9610 直购」"
                    "在各语块里被写成 1021 / 9601，块结构、条目数、标记全对，"
                    "P21–P29 一条不出声；这类数字一旦错位，读者按错代码报关。"
                    "v1.48 补「N 万」同义面分组（整值/千位读法），否则 47 语全红；"
                    "v1.52 补近形分级（1476↔1477 升 error），把「同块两处同数改一"
                    "漏一」从 warning 噪声里拔出来。v2.15 把母版中文字数词（第二百"
                    "二十四条之一）折叠进缺号面，译文写 224 不再被记成杜撰。"
                    "v2.16（REG245 ja/ko 实证）：母版块无数字时原判据整块跳过，"
                    "译语在官方全文块多插数字无人拦——ja/ko 首段与议定书条、"
                    "附加声明括注共 4 处被误插「公告第 244 号」（补数字锚时误做全文"
                    "替换，污染官方措辞），机检全绿、靠逐语直读才发现。现补"
                    "「官方块（marker 后）母版该块无数字而译语多出标识型数字」"
                    "warning 一支。射程收窄为「3 位纯数字 + 母版全篇存在」，"
                    "排除年份/万·亿展开值/小数：全库 164 条法规探针零命中，"
                    "不误伤存量；注入 244 必报。解读段不在射程（允许带文号），"
                    "insight 无 marker 不适用。"
                    "v2.x（REG301 回流）：母版中文金额数词「一千元/一万元」此前只在"
                    "条号面折叠，未进金额面；47 语把罚款写作 1000/10000 时同一块"
                    "全报「多出母版没有的数字」。补 (中文数词)元 折叠进 want/known："
                    "金额本地化为西文阿拉伯数字属站方口径，不再假报；金额写错仍报缺号。"
                    "v2.x（REG302 回流）：母版「3万元以下」「1万元以上」这类"
                    "阿拉伯数字+万/亿+元 的写法，旧正则从裸「万元」误折出 10000，"
                    "致 49 语同一块全报缺 10000。金额正则加负向后顾 (?<![\d])，"
                    "仅中文数词前导才折叠，阿拉伯数字+万 交给 id_numbers 处理。"
                    "v2.17（REG305 回流）：母版裸年份「2006 / 2018 / 2019」在译语"
                    "按本语日期习惯写成 `12.4.2006`、`20060429`、`29.04.06` 时，"
                    "`id_numbers` 把年月日吞成 6–8 位连串，既误报「缺年份」又误报"
                    "「多出母版没有的数字」。新增日期形态识别：仅当连串可拆成"
                    "合法月/日/年（4 位或 2 位年份）且该年份在母版本块 want 中，"
                    "才把连串从 got 移出并补回裸年份；真漏写、错写年份仍报 error。"
                    "v2.18（REG304 回流）：母版金额写「1万元/5万元」（want 折出 "
                    "10000/50000），11 语按本语计数习惯写「10 ezer / 50 tisuća / "
                    "10 тисяч / 1 หมื่น / 50 riba / 10 آلاف」这类「数字+本语千/万"
                    "单位词」面，ASCII 数字仅 10/50（两位数被 id_numbers 过滤），"
                    "折不出万位值，同一罚则块全报缺号。新增 local_unit_faces 把译语"
                    "单位词面折成与母版 wan_face_groups 同构的 {N, N*mult, N*10}，"
                    "只补 got 等价面、不改 want/known：金额写错仍报缺，防线不削弱。"
    "v2.x（REG311 回流）：金额字符类补「千」。母版「处五千元以上五万元以下罚款」"
    "旧正则折不出 5000，47 语按站方口径写 5000 时同一罚则块全报「多出与母版近形"
    "的 5000」；千进类后 want 含 5000/50000，写错金额（500/5000 漏一位）仍报缺号。"
    "【REG337 回流 2026-11-29】_MONEY_WORD_RE 原只收 yuan/juan/少数语音译，"
    "bn/ca/hi/ne/th 用本语文字数词 + 本语 yuan 音译（ইয়ান/iuans/युआन/หยวน）"
    "写罚则金额时 v2.19 放松不生效，14 罚则块 × 6 语共 81 条误报缺号。"
    "补 5 语 yuan 音译正形（人民币金额的本语通称，非本币；vi đồng 是本币不收），"
    "写错数字仍由 near 支报 error，防线不削弱。"
    "v2.20（REG364 回流 2026-12-03）：译语汉字数字条号（ja「第百二十六条」引用《食品安全法》第一百二十六条）不在 id_numbers 射程，被判「缺 126」。新增 cn_ordinal_faces 折进 got，只补等价面；条号写错仍报缺号。"
    "【REG311 回流 2026-12-01】id_numbers 的空格分组折叠把块首条号与后续千分位"
    "金额并成一个假巨数：hy 写 `Հոդված 81 300 000 յուանից`（条号后不接终止符），"
    "81 与 300 000 粘成 81300000，同一块既报「缺 300/300000」error 又报"
    "「多出 81300000」warning。47 语条号后带句点或粗体标记故不中招，但口径缺陷"
    "与语向无关——少写一个句点即同坑。新增 ordinal_glue：仅当粘连串首段等于母版"
    "块首「第N条」的 N、该 N 是译语块内首个数字、且拆出的尾串恰在母版本块 want 中"
    "时，才移出粘连串并补回拆分面；金额真写错（尾串不在 want）三条不成立，"
    "缺号 error 照报。"
    "v2.21（REGF08 回流，2026-12-17，ra-write-2）：ko 稿写「04090000 천연꿀로」"
    "（天然蜂蜜），local_unit_faces 把「04090000 천」读成数量单位，折出母版"
    "根本没有的 4090000000，P36 报「多出标识型数字」——数字在译文里并不存在，"
    "属判据自造。韩语「천/만/억」既是单位也是普通词首（천연/만약/억울），新增"
    "unit_faces_guarded：单位词后紧跟谚文字母即粘连词首，掩后再折一遍，只保留"
    "边界干净或母版 want 要的面；「1만원/3만위안/5천달러」后接货币量词仍按单位"
    "折（_KO_UNIT_TAIL_OK）。自检补 3 条断言：假巨数不报、母版要的面保留、"
    "边界干净的面保留。",
}

# 「一千元 / 一万元 / 三万元以上」→ 1000 / 10000 / 30000（含万·亿）
# REG311 回流：字符类补「千」。旧类含「百」不含「千」，母版「处五千元以上五万元
# 以下罚款」只折出 50000，47 语按站方口径写 5000 时同一块全报「与母版数字近形的
# 多出 5000」error（94 条）。千进类后 _cn_amount 走 cn_number_to_int("五千")=5000；
# 「一千万元」仍按万位分支折成 10000000，「5000元」「3万元」等阿拉伯面继续被
# (?<![\d]) 挡住，不改变 REG302 的既有断言。
_CN_MONEY_RE = re.compile(r"(?<![\d])([零一二三四五六七八九十百千两]+[万亿]?)元")

# REG304 三件套（_LOCAL_UNIT_RE/_LOCAL_UNIT_MULT/local_unit_faces）已上移
# core/consts/text_patterns.py（v2.30 第 5 批）：P19 关键编号面共用同一
# 词表，不再插件内复制；本插件改为 import（行为不变）。

def _is_localized_date_token(tok, year):
    """6–8 位纯数字串是否是可拆成合法月/日/年的本地化日期。

    id_numbers 会抹掉点和空格，把 `12.4.2006`→`1242006`、`20060429`→
    `20060429`、`29.04.06`→`290406`。只认「三段分别 1–4 位、其中一段是
    母版 want 中的 4 位年份（或对应 2 位年份）、另两段是合法日与月」的串；
    普通监管代码即便含年份数字也不会被误当日期。
    """
    n = len(tok)
    if not tok.isdigit() or not 6 <= n <= 8:
        return False
    y4, y2 = year, year[2:]
    for i in range(1, min(4, n - 2) + 1):
        for j in range(i + 1, min(i + 4, n - 1) + 1):
            parts = (tok[:i], tok[i:j], tok[j:])
            if len(parts[2]) > 4 or any(not p.isdigit() for p in parts):
                continue
            for k in range(3):
                if parts[k] != y4 and not (len(parts[k]) == 2 and parts[k] == y2):
                    continue
                rest = [parts[a] for a in range(3) if a != k]
                if any(len(x) > 2 for x in rest):
                    continue
                vals = [int(x) for x in rest]
                if k == 0:
                    # 年在首：`YYYY.MM.DD` / `YY.MM.DD`，后两段按「月,日」定序
                    if 1 <= vals[0] <= 12 and 1 <= vals[1] <= 31:
                        return True
                elif k == 2:
                    # 年在尾：`DD.MM.YYYY` 与 `MM.DD.YYYY` 两种语序皆可
                    if (1 <= vals[0] <= 31 and 1 <= vals[1] <= 12) or \
                       (1 <= vals[0] <= 12 and 1 <= vals[1] <= 31):
                        return True
                else:
                    # 年中：前后各为日/月，两种语序皆可
                    if (1 <= vals[0] <= 31 and 1 <= vals[1] <= 12) or \
                       (1 <= vals[0] <= 12 and 1 <= vals[1] <= 31):
                        return True
    return False


def unit_faces_guarded(block, want):
    """本语数量单位面（含韩语粘连词首防护）。

    REGF08 回流（2026-12-17，ra-write-2）：ko 稿写「04090000 천연꿀로」（天然
    蜂蜜），local_unit_faces 把「04090000 천」读成「0409 万 × 1000」，折出母版
    根本没有的 4090000000，P36 报「多出标识型数字 4090000000」——数字表里
    并不存在这个数，属判据自造。单位词后紧跟谚文字母即粘连词首（천연/만약/
    억울），不是数量单位。

    处理：先按原逻辑折一遍，再掩掉粘连单位折一遍，只保留「边界干净」或
    「母版 want 确实要」的面。母版要的面一律保留（如「3만원」在 want 里），
    金额真写错仍走缺号 error，防线不削弱；其他语向无韩文单位，行为不变。
    """
    loose = local_unit_faces(block)
    if not loose:
        return loose
    def _mask(m):
        tail = (m.string or "")[m.end():m.end() + 3]
        if any(tail.startswith(ok) for ok in _KO_UNIT_TAIL_OK):
            return m.group(0)
        return "　"
    strict = local_unit_faces(_KO_GLUED_UNIT_RE.sub(_mask, block or ""))
    return loose & (strict | set(want or ()))


def localized_date_years(got, want):
    """返回（被本地化日期吞掉的连串集合, 应补回的裸年份集合）。

    REG305 回流：母版块写「2006年4月29日 / 2006年9月1日」，各语按本地化习惯
    写成 `12.4.2006`（bg）、`12.04.2006`（cs）、`2006.04.12`（hu）或
    `29.04.06`（2 位年份）。`id_numbers` 把年月日吞成 6–8 位连串，既误报
    「缺年份」又误报「多出母版没有的数字」。只把形态合法、年份出现在母版
    本块 want 中的日期连串移出 got，并补回裸年份；真漏写/错写年份、监管
    代码含年份数字均不受影响。
    """
    years = {w for w in want
             if len(w) == 4 and w.isdigit() and 1900 <= int(w) <= 2100}
    if not years:
        return set(), set()
    date_tokens, found = set(), set()
    for tok in got:
        if not tok.isdigit() or not 6 <= len(tok) <= 8:
            continue
        for y in years:
            if _is_localized_date_token(tok, y):
                date_tokens.add(tok)
                found.add(y)
    return date_tokens, found


def _th_buddhist_year(e, want):
    """A-10 阶段 3 回流（2026-12-02）：th 佛历年份本地化判定。

    母版写公历「2026」、泰语写佛历「2569」（= 2026 + 543）时，2569 是本地化
    年份，不是译者补的数字。仅当 e 为 4 位纯数字、且 (e - 543) 恰在母版本块
    want 的 4 位公历年份集合中，才判为佛历年份放行；真漏写/错写年份（e-543
    不在 want）、非年份数字（如监管代码）仍照报。
    """
    if not (e.isdigit() and len(e) == 4):
        return False
    y = int(e) - 543
    return any(len(w) == 4 and w.isdigit() and int(w) == y
               and 1900 <= y <= 2100 for w in want)


def _cn_amount(s):
    """中文金额词干 → 整数；cn_number_to_int 不收「万/亿」，此处补位。"""
    if s.endswith("万"):
        base = cn_number_to_int(s[:-1])
        return (base if base is not None else 1) * 10000
    if s.endswith("亿"):
        base = cn_number_to_int(s[:-1])
        return (base if base is not None else 1) * 100000000
    return cn_number_to_int(s)


def cn_money_values(block):
    """母版中文金额数词的西文展开值集合（REG301 回流）。"""
    out = set()
    for m in _CN_MONEY_RE.finditer(block):
        v = _cn_amount(m.group(1))
        if v is not None and v >= 100:
            out.add(str(v))
    return out


# REG364 回流：ja 把《食品安全法》「第一百二十六条」写成「第百二十六条」（日语法令
# 惯用汉字数字条号，省略前导「一」），P36 只认 ASCII 数字，判「缺 126」；同篇其它块
# 母版阿拉伯编号均正常，唯独汉字条号引用被判缺号。译文侧汉字数字条号与阿拉伯数字
# 等价，折进 got 只补等价面，不改 want/known——条号真写错（写成别的数字）仍是缺号。
_CN_ART_RE = re.compile(r"第([〇零一二三四五六七八九十百千两]+)[条條]")


def cn_ordinal_faces(block):
    """译语汉字数字条号（第百二十六条）→ 阿拉伯面集合（只折 ≥100，与 P36 射程对齐）。"""
    out = set()
    for m in _CN_ART_RE.finditer(block):
        try:
            v = cn_number_to_int(m.group(1))
        except Exception:
            continue
        if v is not None and v >= 100:
            out.add(str(v))
    return out


def _mask_links(text):
    return re.sub(r"\]\([^)]*\)", "]", text)

# v2.19（站方 11-29 清单回流）：译语用本语文字数词表达金额
# （five-hundred yuan / fünfhundert Yuan / 五百元）时，块内没有阿拉伯数字，
# 旧判据把母版中文金额折叠出的 want（500 等）判成缺号。这里只放松 miss 侧：
# 若 want 值来自中文金额折叠（money）且译语块内有金额词（元/yuan 等），
# 视为金额在场，跳过该 want 的缺号。金额数字写错仍由 near（近形多出）报，
# 金额整段漏译（块内无金额词）仍报缺号——防线不削弱。
_MONEY_WORD_RE = re.compile(
    r"yuan|juan|iuan|iuans|\u0987\u09af\u09bc\u09be\u09a8|\u092f\u0941\u0906\u0928|\u0e2b\u0e22\u0e27\u0e19|\u0458\u0443\u0430\u043d|\u0baf\u0bc1\u0bb5\u0bbe\u0ba9\u0bcd|\u064a\u0648\u0627\u0646|\u06cc\u0648\u0627\u0646|\u5143|\u5186|\u30e4\u30f3|\u76e4|"
    r"\u044e\u0430\u043d|\u03b3\u03b9\u03bf\u03c5\u03ac\u03bd|\uc6d0|dirham|dinar|rupee|ruble|"
    r"lira|peso|franc|yen|won|ringgit|baht|real|"
    r"\u0930\u0941\u092a\u092f|\u0dbb\u0dd4\u0daa4|\u0e1a\u0e32\u0e17",
    re.I)


def _money_present(block):
    return bool(_MONEY_WORD_RE.search(block or ""))


# REG311 回流：条号与后续千分位分组被 id_numbers 粘连成一个假巨数。
# hy 条号标题按本语习惯写 `Հոդված 81 300 000 յուանից`（条号后不接终止符），
# id_numbers 的「空格分组」折叠把 81 与 300 000 并成 81300000：母版 want
# （300000 / 300）判「缺号」error，粘连串又判「多出数字」warning。其余 47 语
# 条号后带「.」或 `**`，折叠链被断开，所以只有 hy 落坑——但这是判据口径问题
# 而非稿面问题：任何语向只要「条号 + 空格分组金额」同形即同坑
# （ru/uk/be 少写一个句点就是 `Статья 81 300 000`）。
# 只在同时满足三条硬条件时按拆分读法放行：
#   (a) 连串首个短数字 == 母版块首「第N条/第N章」的 N；
#   (b) 该 N 是译语块内第一个数字（确为块首条号，不是句中引用）；
#   (c) 拆出的尾串恰等于母版本块 want 中的某个值。
# 金额真写错（尾串不在 want）时三条不成立，缺号 error 照报——防线不削弱。
_ORD_HEAD_RE = re.compile(r"^\s*第\s*([0-9]+|[零一二三四五六七八九十百千两]+)\s*[条章]")
_SP_G = "[ \\u00a0\\u202f]"


def block_ordinal(block):
    """母版块首「第N条 / 第N章」的阿拉伯 N；块首不是条号则返回空串。"""
    m = _ORD_HEAD_RE.match(block or "")
    if not m:
        return ""
    s = m.group(1)
    if s.isdigit():
        return str(int(s))
    v = cn_number_to_int(s)
    return str(v) if v else ""


def ordinal_glue(got, want, block, ord_str):
    """返回（应移出的粘连串, 应补回的拆分面）。判定条件见上方注释。"""
    if not ord_str or not want:
        return set(), set()
    m = re.search(r"(?<![\d.,])" + re.escape(ord_str) +
                  r"((?:" + _SP_G + r"\d{3}){1,})", block or "")
    if not m or re.search(r"\d", (block or "")[:m.start()]):
        return set(), set()
    tail = re.sub(r"[^\d]", "", m.group(1))
    comp = ord_str + tail
    if comp not in got or comp in want or tail not in want:
        return set(), set()
    add = {tail}
    for g in re.findall(r"\d{3}", m.group(1)):
        if g in want:
            add.add(g)
    return {comp}, add


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        mblocks = art.blocks(ml)
        src = [_mask_links(x) for x in mblocks]
        try:
            mi = mblocks.index(ORIGINAL_MARKER)     # 官方全文起点；insight 无 marker
        except ValueError:
            mi = -1
        base = [id_numbers(x) for x in src]
        cn = []
        for x in src:
            fold = set()
            for m in _CN_ORD_RE.finditer(x):
                v = cn_number_to_int(m.group(1))
                if v is not None and v >= 100:
                    fold.add(str(v))
            cn.append(fold)
        money = [cn_money_values(x) for x in src]   # REG301：金额面折叠
        year = [cn_year_fold(x) for x in src]       # REG308：中文年份（含 ○）折叠
        known = set().union(*base) if base else set()
        if any(cn):
            known |= set().union(*cn)
        if any(money):
            known |= set().union(*money)
        if any(year):
            known |= set().union(*year)
        wan = [wan_face_groups(x) for x in src]
        ords = [block_ordinal(x) for x in src]     # REG311：条号粘连拆分用
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            for bi, blk in enumerate(art.blocks(lg)):
                if bi >= len(base) or _block_kind(blk) in ("TABLE", "CODE", "IMG"):
                    continue
                want = base[bi] | cn[bi] | money[bi] | year[bi]
                if not want:
                    # v2.16：母版该块无数字 → 原判据整块跳过。官方全文块多出
                    # 「母版全篇存在的 3 位纯数字」＝把别处的公告号/代码误插本块
                    # （补锚全文替换所致），按 warning 报。年份/万·亿展开值/
                    # 小数不在射程，避免本地化误报。
                    if mi >= 0 and bi > mi:
                        extra3 = sorted(v for v in id_numbers(_mask_links(blk))
                                        if len(v) == 3 and v.isdigit() and v in known)
                        if extra3:
                            emit(RULE, "warning", "%s/%s" % (lg, art.slug),
                                 "第%d块（官方全文）多出母版该块没有的标识型数字 %s"
                                 "（官方措辞不得增删，疑为补锚时误插）"
                                 % (bi + 1, " / ".join(extra3[:5])))
                    continue
                got = id_numbers(_mask_links(blk))
                # v2.19：译语全篇数字集合，用于块对齐降级（编号被拆到别块）
                lang_all_got = id_numbers(_mask_links("\n".join(art.blocks(lg))))
                # REG304：译语「数字 + 本语千/万单位词」金额面折进 got，
                # 与母版 wan_face_groups 的 {N, N*10000, N*10} 对齐。
                # REGF08：单位词后紧跟谚文字母（천연/만약）不是数量单位，
                # 只保留边界干净或母版 want 要的面，避免自造假巨数。
                got = got | unit_faces_guarded(blk, want)
                # REG364：译语汉字条号（第百二十六条）与阿拉伯等价
                got = got | cn_ordinal_faces(blk)
                # REG305：本地化日期串中的年份分量补位（不改变 want/known）
                date_tokens, date_years = localized_date_years(got, want)
                got = (got - date_tokens) | date_years
                # REG311：条号与千分位金额粘连（`Հոդված 81 300 000`）按拆分读法放行
                glue_drop, glue_add = ordinal_glue(got, want, _mask_links(blk), ords[bi])
                if glue_drop:
                    got = (got - glue_drop) | glue_add
                # v2.19：只放松 miss 侧——
                #  (a) 块对齐：want 值在译语全篇出现（判据块切分拆开）→ 不报；
                #  (b) 文字数词金额：money 来源 want 且译语块含金额词 → 不报。
                money_set = money[bi]
                miss = sorted(v for v in want - got
                              if not any(v in g and (g & got) for g in wan[bi])
                              and not (v in lang_all_got)          # (a)
                              and not (v in money_set and _money_present(blk)))  # (b)
                extra = sorted(got - want)
                near = [e for e in extra
                        if any(_near_num(e, w) for w in want)
                        and not (money[bi] and _money_present(blk))]
                if miss:
                    emit(RULE, "error", "%s/%s" % (lg, art.slug),
                         "第%d块缺少母版中的编号/代码 %s（块内实际：%s）%s；"
                         "若译语以拼写数词书写该值（如 bn ত্রিশ হাজার / "
                         "hu harmincezer / el τριάντα χιλιάδες），同样判缺——"
                         "金额/编号一律改用阿拉伯数字对齐母版锚"
                         % (bi + 1, " / ".join(miss[:5]),
                            " / ".join(sorted(got)[:6]) or "无",
                            date_hint(src[bi], miss)))
                if near:
                    emit(RULE, "error", "%s/%s" % (lg, art.slug),
                         "第%d块多出与母版数字近形的 %s（疑为错写/漏改一处，逐字核对）"
                         % (bi + 1, " / ".join(near[:5])))
                other = [e for e in extra if e not in near and e not in known]
                # A-10 阶段 3 回流（2026-12-02）：th 用佛历纪年（公历 + 543），
                # 母版写「2026」、th 写「ปี 2569 (2026)」时 2569 是本地化年份，
                # 不是译者补的数字。只当 e 为 4 位数字、且 (e - 543) 恰在母版
                # 本块 want（年份集合）中，才从 other 移出；真漏写/错写年份、
                # 非年份数字仍照报（e - 543 不在 want 或 e 非 4 位）。
                if lg == "th":
                    other = [e for e in other
                             if not _th_buddhist_year(e, want)]
                if other:
                    emit(RULE, "warning", "%s/%s" % (lg, art.slug),
                         "第%d块多出母版没有的数字 %s（可能是译者补的年份/汇率，需确认）"
                         % (bi + 1, " / ".join(other[:5])))


