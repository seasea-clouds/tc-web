# -*- coding: utf-8 -*-
"""自检：P32 —— 金额只用元/美元；韩币同形词「원 등록증」不得误报。

REG299 回流：原判据把条款序号旁的「원 등록증」（原注册证）判成 KRW。
本臂为「减少误报」型改动，故不用注入转红模式，直接对判据函数做
行为断言：同形词绿、真金额红、REG18 旧例不回归、他币不回归。
"""
import importlib.util
import sys
from pathlib import Path

_here = Path(__file__).resolve()
# 草稿在 tmp/rule-draft/arm/（parents[3] 为根），导入后在 submission-kit/selftest/
# （parents[2] 为根）；两者都试，取真正含 submission-kit/plugins 的那个。
__ROOT = None
for _p in _here.parents:
    if (_p / "submission-kit" / "plugins" / "numbers-foreign-currency.py").exists():
        _ROOT = _p
        break
if _ROOT is None:
    raise SystemExit("找不到 submission-kit/plugins 根目录")
KIT = _ROOT
# 草稿态优先用草稿插件（尚未 import 时验证臂本身）；导入后草稿仍在 tmp，
# 但两份内容此时一致，指向哪份都对。
_DRAFT = _here.parent.parent / "plugin" / "numbers-foreign-currency.py"
PLUGIN = _DRAFT if _DRAFT.exists() else (
    KIT / "submission-kit" / "plugins" / "numbers-foreign-currency.py")
sys.path.insert(0, str(KIT / "submission-kit"))


def _load():
    sp = importlib.util.spec_from_file_location("p32_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _table():
    import sqlite3
    c = sqlite3.connect(str(KIT / "submission-kit" / "data" / "glossary.db"))
    t = {}
    for key, val in c.execute(
            "select key,value from lexicons where id='forbidden-currency'"):
        t.setdefault(key, []).append(val)
    c.close()
    return t


def main():
    m = _load()
    table = _table()

    def hits(body):
        return m.foreign_currency_hits(table, body)

    checks = [
        # (期望命中数, 文本, 说明)
        (0, "\uc6d0 \ub4f1\ub85d\uc99d\uc744 \uc2e0\uccad\ud55c\ub2e4",
         "REG299 \uc6d0\ub4f1\ub85d\uc99d\uff08\uc6d0 \uc8fc\uc11d\uff09\ub294 \ub3cc\ub9ac"),
        (0, "(1) \uc6d0 \ub4f1\ub85d\uc99d \uc774\uc81c",
         "REG299 \uc870\ud56d\ubc88\ud638 \uc624\ubc84\ub9cc \uc6d0\ub4f1\ub85d\uc99d \ub3cc\ub9ac"),
        (0, "(1) \uc6d0 \uc2e0\uace0 \ubc0f \uc6d0 \ud5c8\uac00",
         "\uc6d0\uc2e0\uace0/\uc6d0\ud5c8\uac00 \ub3cc\ub9ac"),
        (0, "\uc6d0\ub8cc \ubc0f \uc644\uc81c\ud488",
         "REG18 \uc6d0\ub8cc \uaea4\ud569\uc0b0\ud488 \ub3cc\ub9ac"),
        (0, "(1)\uc6d0\ub8cc \ubc0f \uc644\uc81c\ud488",
         "REG18 \uc870\ud56d\ubc88\ud638\uc640 \uc6d0\ub8cc \ub3cc\ub9ac"),
        (1, "5000\uc6d0", "\uc9c4\uc815 \ud55c\uc6d0 \uc544\ub204\uc2a4 \uc5ec\uc804 \ud3ed"),
        (1, "5000 \uc6d0 \uc0c1\ub2f9", "\uc9c4\uc815 \ud55c\uc6d0 \uacf5\ubc31 \uc5ec\uc804 \ud3ed"),
        (1, "360 yen", "\uc5bc\ud654 \ub3d9\uc804 \ubcf4\ud638 \ub3c4 \ud3ed"),
        (1, "500 euro", "\uc720\ub85c \ub3d9\uc804 \ubcf4\ud638 \ub3c4 \ud3ed"),
        (1, "500 \u0440\u0443\u0431\u043b", "\ub8e8\ubcf4 \ub3d9\uc804 \ubcf4\ud638 \ub3c4 \ud3ed"),
        # REG308: 越南语 đồng 同形词（年份/序号邻近窗口）
        (0, "quy định cũ năm 1999 đồng thời bị bãi bỏ",
         "REG308 1999年同时废止，đồng thời为同形词，非VND"),
        (0, "(4) bản sao hợp đồng mua hàng",
         "REG308 合同副本，hợp đồng为同形词"),
        (0, "được Hội đồng Nhà nước phê duyệt 1999",
         "REG308 国务院会议，Hội đồng为同形词"),
        (1, "50000 đồng", "真实越南盾金额仍报"),
        # REG306: 本语货币词（此前词表只收 7 种）
        (1, "10000 лва", "保加利亚列弗 BGN 命中"),
        (1, "30000 динара", "塞尔维亚第纳尔 RSD 命中"),
        (0, "допълване на материалите", "лва 是补充的子串，不误报"),
        # REG313: 人民币罚款误写本币，5 语注入必红；正确 yuan 本语词形不红
        (2, "20000 manatdan 100000 manata qədər cərimə",
         "REG313 az 本币误译马纳特，必报"),
        (2, "20000 դրամից 100000 դրամ տուգանք",
         "REG313 hy 本币误译德拉姆，必报"),
        (1, "штраф ад 20000 да 100000 рублёў",
         "REG313 be 本币误译卢布，必报"),
        (2, "20000 रुपैयाँदेखि 100000 रुपैयाँसम्म जरिवाना",
         "REG313 ne 本币误译卢比，必报"),
        (1, "රුපියල් 20000 ත් 100000 ත් අතර දඩයක්",
         "REG313 si 本币误译卢比（前置语序），必报"),
        (0, "20000 yuandan 100000 yuana qədər cərimə",
         "REG313 az 正确人民币 yuan 不误报"),
        (0, "රුවාන් 20000 ත් 100000 ත් අතර දඩයක්",
         "REG313 非本币词形不误报"),
        # REG337: 数字+만/천/억+원 是真金额（人民币误写韩元），不得按「原X」跳过
        (1, "5만원 이상 10만원 이하의 벌금",
         "REG337 万韩元误译人民币罚款，必报"),
        (1, "5천원 이상의 벌금",
         "REG337 千韩元误译人民币罚款，必报"),
        (0, "1만 위안 이하의 벌금",
         "REG337 正确人民币 위안 不误报"),
        (0, "(1) 원 등록증 이제",
         "REG337 回流后原注册证同形词仍不误报"),
        # REG378: 越南语 đồng phục（校服）同形词，不得误报 VND
        (0, "(2) Đồng phục học sinh, đồ lót và sản phẩm sợi cho trẻ sơ sinh",
         "REG378 款项序号(2)邻近的 đồng phục(校服)为同形词，非VND"),
        (0, "(1) Đồng phục học sinh chỉ được bán sau khi kiểm nghiệm定义",
         "REG378 款项序号邻近校服不误报"),
        (1, "50000 đồng tiền phạt", "REG378 真越南盾金额仍报（不因 phục 跳过）"),
        # REG396 回流：原子能法 đồng vị（同位素）高频，句内数字窗口不得误判 VND
        (0, "Đồng vị phóng xạ là các nuclit có cùng số hiệu nguyên tử (6) nhưng khối lượng khác nhau",
         "REG396 đồng vị（同位素）为同形词，非VND"),
        (0, "ứng dụng đồng vị phóng xạ, thiết bị phát bức xạ (32) và các loại tương tự",
         "REG396 đồng vị + 条号数字 不误报"),
        (0, "năm 2025 đồng thời quy định tại Điều 61",
         "REG396 đồng thời 仍为同形词"),
        (1, "50000 đồng", "REG396 结构判据下真金额仍报"),
        (1, "5 triệu đồng tiền phạt", "REG396 带本语单位(兆)的真金额仍报"),
        (1, "1,5 tỷ đồng", "REG396 带小数与本语单位(十亿)的真金额仍报"),
    ]
    fails = 0
    for exp, body, desc in checks:
        got = len(hits(body))
        ok = got == exp
        if not ok:
            fails += 1
        print("  %-4s exp=%d got=%d %s"
              % ("OK" if ok else "FAIL", exp, got, desc))
    print("numbers-foreign-currency.py\uff1a%d \u7528\u4f8b\uff0cFAIL %d"
          % (len(checks), fails))
    return 1 if fails else 0


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
