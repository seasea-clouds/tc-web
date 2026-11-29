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
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "稿件面向中国跨境业务，金额统一用「元」「美元」；混入欧元/日元/卢布会让读者以为报价币种不同。邻近判定是必需的：白俄「перавады вон」是「汇出」、韩语「원료」是「原料」，都含货币同形词却没有金额含义。REG299 回流：原逻辑只跳过 원 紧跟谚文（원료/원인/원문/오염원），NMPA/化妆品/医疗器械类法规的「원 등록증／원 신고／원 허가」（原注册证/原备案/原许可）中条款序号数字落入 ±3 窗口被误判成 KRW；新增「원 + 空格 + 谚文名词」且后方非紧贴金额数字时按「原X」同形词跳过，真金额 5000원 / 5000 원 상당 仍命中。REG308 回流：越南语 đồng（盾）与高频词 đồng thời（同时）/hợp đồng（合同）/Hội đồng（会议）/đồng ý（同意）同形，「旧规定 1999 đồng thời 废止」中年份落入邻近窗口被误判成 VND；新增后接固定词条同形词跳过，真金额「50000 đồng」仍命中。REG313 回流：五语把人民币罚款写成读者本国货币（az manatdan/manata、hy դրամից/դրամ、be рублёў、ne रुपैयाँदेखि/सम्म、si රුපියල්），因 forbidden-currency 词表未收这些本币标签与屈折形而漏检；补 AZN/AMD/BYN/NPR/LKR 共 16 形（含 -dan/-dan/-from/-to 等屈折形与前置语序）。注入自证 5 语全红、clean 本语 yuan 不红；10243 个存量稿件文件零假红。人民币正形先例取 REG302/REG304 已交付篇，不自造词形。",
}

def _digit_adjacent(body, start, end, span=3):
    """True when a digit sits right next to the [start:end) slice.

    A wide window is what produced false positives: Korean
    "\uad6d\ubb34\uc6d0\ub839 443\ud638" (State Council decree No. 443) puts a number
    near the won-shaped \uc6d0 that is really "won/\uc6d0" as in "source/council".
    Requiring the digit to touch the word keeps those out while still catching
    5000\u5186, 360 yuan and 5000 \uc6d0.
    """
    return bool(_DIGIT_NEAR_RE.search(body[max(0, start - span):start]) or
                _DIGIT_NEAR_RE.search(body[end:end + span]))


def _won_homograph(body, start, end):
    """원 是否作「原／原有」汉字词（원 등록증 原注册证）而非韩元单位。

    REG299（NMPA 2026 年第 52 号）实证：条款序号「(1) 원 등록증」的 1 落入
    _digit_adjacent 的 ±3 窗口，원 被判成 KRW。两类同形词须跳过：
      ① REG18：원 后紧跟谚文音节 → 원료/원인/원문/오염원；
      ② REG299：원 + 空白 + 谚文名词 → 「原X」（원 등록증/원 신고/원 허가）。
    情形②仅在 원 前方不是紧贴的金额数字时跳过——「5000 원 상당」（相当于
    5000 元）前方紧贴数字，属真金额，不能跳过。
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
        return True
    return False


def _dong_homograph(body, start, end):
    """越南语 đồng 是否作同形词（同时/合同/会议/同意等）而非越南盾单位。

    REG308 实证：「quy định cũ năm 1999 đồng thời bị bãi bỏ」（旧规定于
    1999 年同时废止）中年份 1999 落入 ±3 邻近窗口，đồng 被误判为 VND。
    越南语用于金额时写作「N đồng / Nđồng」后接数量短语或句末；而
    đồng thời（同时）、hợp đồng（合同）、Hội đồng（会议/委员会）、
    đồng ý（同意）、đồng bộ（同步）、đồng nhất（一致）均为高频同形词，
    后接固定词条，直接跳过；真金额「50000 đồng」照旧命中。
    """
    tail = body[end:end + 16].lstrip()
    low = tail.lower()
    for homograph in ("thời", "hợp", "bản", "ý", "bộ", "nhất", "dạng",
                      "hành", "ước", "số", "than", " tiền"):
        if low.startswith(homograph):
            return True
    # Hội đồng（会议/委员会）：đồng 前紧邻 "Hội "，整词组为同形词
    pre = body[max(0, start - 6):start].lower()
    if "hội " in pre or "hội" == pre.strip().lower():
        return True
    return False


def foreign_currency_hits(table, body):
    """Other countries' currencies used for money amounts.

    Returns [(label, matched_word), ...]. A match only counts when the word
    sits near a digit, which keeps homographs out — Belarusian
    "перавады вон" (outward transfers) must not read as Korean won.
    """
    out = []
    for label, words in table.items():
        for w in words:
            for m in re.finditer(_MONEY_PRE + re.escape(w) + _MONEY_POST, body, re.I):
                # REG18 逐语机检实测（2026-11-09）：韩语「(1)원료 및 완제품」
                # 的 원료（原料）被判成 KRW 单位——序号 (1) 的数字落在 ±3
                # 邻近窗口内。货币单位「원」后面不接谚文音节；원료 / 원인 /
                # 원문 / 오염원 这类同形词直接跳过，真金额「5000원」照旧命中。
                # REG299 回流：同形词跳过扩展到「원 + 空格 + 谚文名词」
                # （원 등록증 原注册证），见 _won_homograph。
                if w == "원" and _won_homograph(body, m.start(), m.end()):
                    continue
                # REG308: 越南语 đồng 同形词（đồng thời/hợp đồng/Hội đồng…）跳过
                if w == "đồng" and _dong_homograph(body, m.start(), m.end()):
                    continue
                if _digit_adjacent(body, m.start(), m.end()):
                    out.append((label, m.group(0)))
                    break
    return out

def run(view, emit):
    table = forbidden_currency(view)
    for art in view.articles:
        for lg in art.langs:
            for label, word in foreign_currency_hits(table, art.body(lg)):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "金额使用了非指定货币 %s（%r）；只允许「元」与「美元」"
                     % (label, word))

def review(finding, view):
    return finding
