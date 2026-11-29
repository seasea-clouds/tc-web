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
"""
import re

from core.textutil import _block_kind, _near_num, cn_number_to_int, id_numbers, wan_face_groups
from core.consts import _CN_ORD_RE, ORIGINAL_MARKER

# REG308：中文汉字年份（含 ○/〇 圆字）折成 4 位阿拉伯年份。
# 母版发布说明写「二○○三年八月十八日」，各语按本语惯例写 2003；
# cn_number_to_int 不认 ○，原判据折不出 2003，把译语 2003 判成「与 2004
# 近形多出」。按「改判据不改稿」把中文年份折进 want/known，与 REG305
# localized_date_years 同族。
_CN_YEAR_RE = re.compile(r"([〇○零一二三四五六七八九]{4})\s*年")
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

RULE = "P36"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"
ENABLED = True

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
    "的 5000」；千进类后 want 含 5000/50000，写错金额（500/5000 漏一位）仍报缺号。",
}

# 「一千元 / 一万元 / 三万元以上」→ 1000 / 10000 / 30000（含万·亿）
# REG311 回流：字符类补「千」。旧类含「百」不含「千」，母版「处五千元以上五万元
# 以下罚款」只折出 50000，47 语按站方口径写 5000 时同一块全报「与母版数字近形的
# 多出 5000」error（94 条）。千进类后 _cn_amount 走 cn_number_to_int("五千")=5000；
# 「一千万元」仍按万位分支折成 10000000，「5000元」「3万元」等阿拉伯面继续被
# (?<![\d]) 挡住，不改变 REG302 的既有断言。
_CN_MONEY_RE = re.compile(r"(?<![\d])([零一二三四五六七八九十百千两]+[万亿]?)元")

# REG304 回流：母版金额写「1万元/5万元」（want 折出 10000/50000），部分语向
# 按本语计数习惯写成「10 ezer / 50 tisuća / 10 тисяч / 1 หมื่น / 50 riba /
# 10 آلاف」这类「数字 + 本语千/万单位词」面，ASCII 数字只有 10/50（两位数
# 被 id_numbers 过滤），折不出母版的万位值，致 11 语 111 条同一块全报缺号。
# 这里把译语的「数字 + 本语单位词」折成与母版 wan_face_groups 同构的面组
# {N, N*mult, N*10}（千位词 mult=1000、万位词 mult=10000），只补 got 等价面，
# 不改 want/known：金额写错（数字改小/单位词错）仍报缺，防线不削弱。
_LOCAL_UNIT_RE = re.compile(
    r"(?<![\d.])(\d[\d.,\s\u00a0\u202f]*?)\s*("
    r"million|millions|millón|millones|milhão|milhões|milione|milioni|"
    r"miljoen|miljon|milion|миллион|миллиона|миллионов|мільйон|мільёна|мільйона|"
    r"милион|milyon|milió|milijun|milijon|millió|miljoona|"
    r"εκατομμύριο|מיליון|მილიონი|მილიონ|միլիոն|triệu|juta|ล้าน|" r"लाख|লক্ষ|مليون|میلیون|ملین|மில்லியன்|මිලියන|milioni|"
    r"ezer|tisuća|tisíc|tisoč|тисяч|тысяч|хиляди|хиляда|หมื่น|พัน|riba|ribu|"
    r"آلاف|ألف|אלפים|אלף|ათასი|ათას|만|천|억"
    r")(?!\d)", re.I)
_LOCAL_UNIT_MULT = {
    # REG310：母版「100万元」折出 1000000，译语按本语习惯写
    # 「1 million / 10 lakh / 1 juta / 1 triệu」这类「数字+百万单位词」面，
    # ASCII 数字仅 1/10（被 id_numbers 过滤），折不出百万值，同一罚则块全报缺号。
    "million": 1000000, "millions": 1000000, "millón": 1000000,
    "millones": 1000000, "milhão": 1000000, "milhões": 1000000,
    "milione": 1000000, "milioni": 1000000, "miljoen": 1000000,
    "miljon": 1000000, "milion": 1000000, "miliona": 1000000, "миллион": 1000000,
    "миллиона": 1000000, "миллионов": 1000000, "мільйон": 1000000,
    "мільйона": 1000000, "милион": 1000000, "milyon": 1000000,
    "milió": 1000000, "milijun": 1000000, "milijon": 1000000,
    "millió": 1000000, "miljoona": 1000000, "εκατομμύριο": 1000000,
    "מיליון": 1000000, "მილიონი": 1000000, "միլիոն": 1000000,
    "triệu": 1000000, "juta": 1000000, "ล้าน": 1000000,
    "लाख": 100000, "লক্ষ": 100000, "مليون": 1000000, "میلیون": 1000000,
    "ملین": 1000000, "மில்லியன்": 1000000, "මිලියන": 1000000,
    "milioni": 1000000, "მილიონ": 1000000, "мільёна": 1000000,
    "ezer": 1000, "tisuća": 1000, "tisíc": 1000, "tisoč": 1000,
    "тисяч": 1000, "тысяч": 1000, "хиляди": 1000, "хиляда": 1000,
    "หมื่น": 10000, "พัน": 1000, "riba": 1000, "ribu": 1000,
    "آلاف": 1000, "ألف": 1000, "אלפים": 1000, "אלף": 1000,
    "ათასი": 1000, "ათას": 1000, "만": 10000, "천": 1000, "억": 100000000,
}


# REG310 二次回流：部分语向把百万单位词放在数字之前（සිංහල「මිලියන 1ක්」、
# swahili「yuan milioni 1」），正向「数字+单位词」正则覆盖不到。补后置模式，
# 仍只折整值面，写错金额（如 මිලියන 9）折出 9000000 不与 want 对齐，不削弱防线。
_LOCAL_UNIT_AFTER_RE = re.compile(
    r"(?<!\w)(" + _LOCAL_UNIT_RE.pattern.split(")\s*(")[1].split(")(?!\d)")[0] +
    r")\s+(\d+)(?!\d)", re.I)


def local_unit_faces(block):
    """译语『数字 + 本语千/万单位词』金额面 -> 与母版 want 对齐的等价面组。"""
    out = set()
    for m in _LOCAL_UNIT_RE.finditer(block):
        raw = re.sub(r"[\s\u00a0\u202f]", "", m.group(1))
        if not raw or not raw[0].isdigit():
            continue
        try:
            v = int(float(raw.replace(",", "."))) if "." in raw else int(raw)
        except (ValueError, OverflowError):
            continue
        mult = _LOCAL_UNIT_MULT.get(m.group(2).lower(), 0)
        if not mult or v <= 0:
            continue
        # 只补整值面（10 ezer / 1만 → 10000），与母版 want 的万位值对齐。
        # 不补 v（1/10/50）与 v*10（100/500）：这些低位面不在 want 里，
        # 加进去会被 near 判「近形多出」，制造新噪声。
        out.add(str(v * mult))
    for m in _LOCAL_UNIT_AFTER_RE.finditer(block):
        mult = _LOCAL_UNIT_MULT.get(m.group(1).lower(), 0)
        if mult and m.group(2).isdigit():
            v = int(m.group(2))
            if v > 0:
                out.add(str(v * mult))
    return out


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


def _mask_links(text):
    return re.sub(r"\]\([^)]*\)", "]", text)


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
                # REG304：译语「数字 + 本语千/万单位词」金额面折进 got，
                # 与母版 wan_face_groups 的 {N, N*10000, N*10} 对齐。
                got = got | local_unit_faces(blk)
                # REG305：本地化日期串中的年份分量补位（不改变 want/known）
                date_tokens, date_years = localized_date_years(got, want)
                got = (got - date_tokens) | date_years
                miss = sorted(v for v in want - got
                              if not any(v in g and (g & got) for g in wan[bi]))
                extra = sorted(got - want)
                near = [e for e in extra
                        if any(_near_num(e, w) for w in want)]
                if miss:
                    emit(RULE, "error", "%s/%s" % (lg, art.slug),
                         "第%d块缺少母版中的编号/代码 %s（块内实际：%s）"
                         % (bi + 1, " / ".join(miss[:5]),
                            " / ".join(sorted(got)[:6]) or "无"))
                if near:
                    emit(RULE, "error", "%s/%s" % (lg, art.slug),
                         "第%d块多出与母版数字近形的 %s（疑为错写/漏改一处，逐字核对）"
                         % (bi + 1, " / ".join(near[:5])))
                other = [e for e in extra if e not in near and e not in known]
                if other:
                    emit(RULE, "warning", "%s/%s" % (lg, art.slug),
                         "第%d块多出母版没有的数字 %s（可能是译者补的年份/汇率，需确认）"
                         % (bi + 1, " / ".join(other[:5])))


def review(finding, view):
    return finding
