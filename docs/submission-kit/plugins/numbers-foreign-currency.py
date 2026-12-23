# -*- coding: utf-8 -*-
"""P32：金额只用「元」与「美元」，不得出现外币词

外币词（euro/yen/рубл/원…）须紧邻数字才算命中，避开同形词误报。
"""
import re

from core.consts import _DIGIT_NEAR_RE, _MONEY_PRE, _MONEY_POST
from plugins._lexicon import forbidden_currency
RULE = "P32"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "稿件面向中国跨境业务，金额统一用「元」「美元」；混入欧元/日元/卢布会让读者以为报价币种不同。邻近判定是必需的：白俄「перавады вон」是「汇出」、韩语「원료」是「原料」，都含货币同形词却没有金额含义。REG299 回流：原逻辑只跳过 원 紧跟谚文（원료/원인/원문/오염원），NMPA/化妆品/医疗器械类法规的「원 등록증／원 신고／원 허가」（原注册证/原备案/原许可）中条款序号数字落入 ±3 窗口被误判成 KRW；新增「원 + 空格 + 谚文名词」且后方非紧贴金额数字时按「原X」同形词跳过，真金额 5000원 / 5000 원 상당 仍命中。REG308 回流：越南语 đồng（盾）与高频词 đồng thời（同时）/hợp đồng（合同）/Hội đồng（会议）/đồng ý（同意）同形，「旧规定 1999 đồng thời 废止」中年份落入邻近窗口被误判成 VND；新增后接固定词条同形词跳过，真金额「50000 đồng」仍命中。REG313 回流：五语把人民币罚款写成读者本国货币（az manatdan/manata、hy դրամից/դրամ、be рублёў、ne रुपैयाँदेखि/सम्म、si රුපියල්），因 forbidden-currency 词表未收这些本币标签与屈折形而漏检；补 AZN/AMD/BYN/NPR/LKR 共 16 形（含 -dan/-dan/-from/-to 等屈折形与前置语序）。注入自证 5 语全红、clean 本语 yuan 不红；10243 个存量稿件文件零假红。人民币正形先例取 REG302/REG304 已交付篇，不自造词形。REG337 回流：ko 稿 43 处把人民币罚款写成 `N만원/N천원`（万/千韩元），因 _won_homograph 把 `원` 前的单位词 `만/천/억` 当成普通谚文名词，按「原X」同形词跳过而全数漏检；已补「数字+만/천/억+원」仍判真金额。通用口径：同形词跳过规则必须检查货币词前是否紧邻本语数量单位，不能只看是否紧邻阿拉伯数字。"
          "REG378 回流：vi 稿「Đồng phục học sinh」（学生服）中 `Đồng` 与越南盾同形，第13条序号落入邻近窗口被误判成 VND；同形词跳过表补 `phục`（校服）。真金额「50000 đồng」仍命中。",
}

def _digit_adjacent(body, start, end, span=3):
    """True when a digit sits right next to the [start:end) slice."""
    return bool(_DIGIT_NEAR_RE.search(body[max(0, start - span):start]) or
                _DIGIT_NEAR_RE.search(body[end:end + span]))


def _won_homograph(body, start, end):
    """원 是否作「原／原有」汉字词（원 등록증 原注册证）而非韩元单位。

    REG299（NMPA 2026 年第 52 号）实证：条款序号「(1) 원 등록증」的 1 落入
    _digit_adjacent 的 ±3 窗口，원 被判成 KRW。两类同形词须跳过：
      ① REG18：원 后紧跟谚文音节 → 원료/원인/원문/오염원；
      ② REG299：원 + 空白 + 谚文名词 → 「原X」（원 등록증/원 신고/원 허가）。
    情形②仅在 원 前方不是紧贴的金额数字时跳过——「5000 원 상당」前方紧贴数字。
    v2.30（第 5 批）：unit_pats 数字类 \d→\d+，`10천원` 的命中串不再截成 0천원（原 \d 只吃一位数字，KRW 仍命中但串不完整）。REG337 补充：원 前方是本语数量单位 만/천/억 且再前方是数字时（5만원、
    5천원），是真金额而非「原X」，不得跳过。
    """
    # ①紧跟谚文：원료 / 원인 / 원문 / 오염원 等，必为同形词
    if end < len(body) and "\uac00" <= body[end] <= "\ud7a3":
        return True
    # ②원 + 空白 + 谚文名词：「原X」短语
    j = end
    while j < len(body) and body[j].isspace():
        j += 1
    if j < len(body) and "\uac00" <= body[j] <= "\ud7a3":
        k = start - 1
        while k >= 0 and body[k].isspace():
            k -= 1
        # 前方紧贴数字 → 真金额（5000 원 …），不跳过
        if k >= 0 and body[k].isdigit():
            return False
        # REG337：数字 + 만/천/억 + 원（N만원/N천원）也是真金额
        if k >= 0 and body[k] in "\ub9cc\ucc9c\uc5b5":
            p = k - 1
            while p >= 0 and body[p].isspace():
                p -= 1
            if p >= 0 and body[p].isdigit():
                return False
        return True
    return False


def _dong_homograph(body, start, end):
    """越南语 đồng 是否作同形词（同时/合同/会议/同意/同位素）而非越南盾单位。

    REG396 回流（原子能法）：đồng vị（同位素）在本篇出现 40+ 次，`đồng` 后接
    `vị` 不在同形词表，且句内条款序号/年份落入 ±3 数字窗口，被整篇误判成 VND。
    只补词表只能堵一个领域，故加**结构判据**：越南盾金额必然前置数量
    （`50000 đồng` / `5 triệu đồng` / `1,5 tỷ đồng`）；若 `đồng` 前 14 字符内
    没有「数字(+本语单位)」，一律按同形词跳过。
    """
    tail = body[end:end + 16].lstrip()
    low = tail.lower()
    for homograph in ("thời", "hợp", "bản", "ý", "bộ", "nhất", "dạng",
                      "hành", "ước", "số", "than", " tiền", "phục",
                      "vị", "đẳng", "bằng", "hồ", "loạt", "minh", "ruộng"):
        if low.startswith(homograph):
            return True
    pre = body[max(0, start - 6):start].lower()
    if "hội " in pre or "hội" == pre.strip().lower():
        return True
    window = body[max(0, start - 14):start]
    if not re.search(r"\d[\d.,]*\s*(?:(?:nghìn|ngàn|triệu|tỷ|tỉ)\s*)?$", window):
        return True
    return False


def _dong_money(body, start):
    """đồng 前 14 字符内是否有金额数量（含本语单位 nghìn/ngàn/triệu/tỷ/tỉ）。

    REG396：越南盾金额常写成 `5 triệu đồng` / `1,5 tỷ đồng`，数字与货币之间
    隔着单位词，旧的 ±3 邻近窗口抓不到；结构命中后直接计入，不再依赖窗口。
    """
    window = body[max(0, start - 14):start]
    return bool(re.search(
        r"\d[\d.,]*\s*(?:(?:nghìn|ngàn|triệu|tỷ|tỉ)\s*)?$", window))


def foreign_currency_hits(table, body):
    """Other countries' currencies used for money amounts."""
    out = []
    for label, words in table.items():
        for w in words:
            # REG337：_MONEY_PRE 禁止货币词前紧邻字母，韩语「N만원/N천원」
            # 的 원 前是数量单位 만/천/억（谚文字母），常规模式进不来，
            # 须单独给「数字+单位+원」一个匹配形态。
            pats = [_MONEY_PRE + re.escape(w) + _MONEY_POST]
            unit_pats = []
            if w == "원":
                unit_pats = [r"\d+\s*(?:만|천|억)\s*원"]
            hit = None
            for pat in pats + unit_pats:
                for m in re.finditer(pat, body, re.I):
                    if pat in unit_pats:
                        hit = m.group(0)
                        break
                    if w == "원" and _won_homograph(body, m.start(), m.end()):
                        continue
                    if w == "đồng" and _dong_homograph(body, m.start(), m.end()):
                        continue
                    if w == "đồng" and _dong_money(body, m.start()):
                        hit = m.group(0)
                        break
                    if _digit_adjacent(body, m.start(), m.end()):
                        hit = m.group(0)
                        break
                if hit:
                    break
            if hit:
                # 按词形逐个计入（REG313 az/hy/ne 双词形用例期望 2 次），
                # 不可在此 label 级提前 break。
                out.append((label, hit))
    return out


def run(view, emit):
    table = forbidden_currency(view)
    for art in view.articles:
        for lg in art.langs:
            for label, word in foreign_currency_hits(table, art.body(lg)):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "金额使用了非指定货币 %s（%r）；只允许「元」与「美元」"
                     % (label, word))


