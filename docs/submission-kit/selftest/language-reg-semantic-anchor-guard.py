# -*- coding: utf-8 -*-
"""自检：P152 —— 法规正文关键语义锚点词形守卫

三族正反向各测：
  * 方向反转 id/nl/vi：修复后正形不报，原「境内企业」错形报；
  * 合格歧义 ru：успешно прошедших 不报，с положительным результатом 报；
  * 词首错拼 sl：genskim 不报，garskim 报。
守卫：母版块不含锚词不判、未配置语向不判、正形与错形同块并存放行、
错形落在非锚块不判。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

_p = KIT / "plugins" / "language-reg-semantic-anchor-guard.py"
_spec = importlib.util.spec_from_file_location("p152", str(_p))
P152 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P152)

ROWS = [
    # ① 输华方向
    {"lang": "id", "role": "export-to-china", "target": "输华",
     "value": "di Tiongkok"},
    {"lang": "id", "role": "export-to-china-good", "target": "输华",
     "value": "diekspor ke Tiongkok"},
    {"lang": "nl", "role": "export-to-china", "target": "输华",
     "value": "in China"},
    {"lang": "nl", "role": "export-to-china-good", "target": "输华",
     "value": "voor uitvoer naar China"},
    {"lang": "vi", "role": "export-to-china", "target": "输华",
     "value": "tại Trung Quốc"},
    {"lang": "vi", "role": "export-to-china-good", "target": "输华",
     "value": "để xuất khẩu sang Trung Quốc"},
    # ② 合格 / 阳性
    {"lang": "ru", "role": "qualified-inspection", "target": "检验检疫合格",
     "value": "положительным результатом"},
    {"lang": "ru", "role": "qualified-inspection-good", "target": "检验检疫合格",
     "value": "успешно прошедших"},
    # ③ 词首错拼
    {"lang": "sl", "role": "genetic-material", "target": "动物遗传物质",
     "value": "garskim"},
    {"lang": "sl", "role": "genetic-material-good", "target": "动物遗传物质",
     "value": "genskim"},
]

ZH = [
    "进境先办检疫审批；输华生产、加工、存放企业由海关实施注册登记。",
    "第八条海关依法对输华动物和动物遗传物质生产、加工、存放企业实施注册登记管理。",
    "第十五条进境动物和动物遗传物质经检验检疫合格的，海关依法出具证明。",
    "第二条本办法适用于动物和动物遗传物质的检验检疫和监督管理。",
]


def _at(i, text):
    """把译文放在第 i 块（0-based），前序块留空以匹配母版锚块位置。"""
    return [""] * i + [text]


def _check(label, got, want):
    ok = got == want
    print("  %-4s %-34s got=%s want=%s"
          % ("OK" if ok else "FAIL", label, got, want))
    return ok


def main():
    ok = True

    # ---- ① 方向反转：三语正向 + 反向（锚块 = ZH[1]「第八条…输华」）----
    good_id = _at(1, "Company untuk diekspor ke Tiongkok produces animals.")
    ok &= _check("id 正形放行", P152.evaluate(ZH, good_id, ROWS, "id"), [])

    bad_id = _at(1, "Badan usaha di Tiongkok memproduksi hewan.")
    ok &= _check("id 境内企业误译报红",
                 P152.evaluate(ZH, bad_id, ROWS, "id"), [(2, "export-to-china", "输华")])

    good_nl = _at(1, "Ondernemingen voor uitvoer naar China produceren dieren.")
    ok &= _check("nl 正形放行", P152.evaluate(ZH, good_nl, ROWS, "nl"), [])

    bad_nl = _at(1, "Ondernemingen in China produceren dieren.")
    ok &= _check("nl 境内企业误译报红",
                 P152.evaluate(ZH, bad_nl, ROWS, "nl"), [(2, "export-to-china", "输华")])

    good_vi = _at(1, "Cơ sở để xuất khẩu sang Trung Quốc sản xuất động vật.")
    ok &= _check("vi 正形放行", P152.evaluate(ZH, good_vi, ROWS, "vi"), [])

    bad_vi = _at(1, "Các cơ sở tại Trung Quốc sản xuất động vật.")
    ok &= _check("vi 境内企业误译报红",
                 P152.evaluate(ZH, bad_vi, ROWS, "vi"), [(2, "export-to-china", "输华")])

    # ---- ② 合格 / 阳性（锚块 = ZH[2]「第十五条…检验检疫合格」）----
    good_ru = _at(2, "ввозимых животных, успешно прошедших карантинный контроль")
    ok &= _check("ru 合格正形放行", P152.evaluate(ZH, good_ru, ROWS, "ru"), [])

    bad_ru = _at(2, "ввозимых животных с положительным результатом")
    ok &= _check("ru 阳性误译报红",
                 P152.evaluate(ZH, bad_ru, ROWS, "ru"),
                 [(3, "qualified-inspection", "检验检疫合格")])

    # ---- ③ 词首错拼（锚块 = ZH[3]「第二条…动物遗传物质」）----
    good_sl = _at(3, "živalmi in živalskim genskim materialom")
    ok &= _check("sl genskim 正形放行", P152.evaluate(ZH, good_sl, ROWS, "sl"), [])

    bad_sl = _at(3, "živalmi in živalskim garskim materialom")
    ok &= _check("sl garskim 错拼报红",
                 P152.evaluate(ZH, bad_sl, ROWS, "sl"),
                 [(4, "genetic-material", "动物遗传物质")])

    # ---- 守卫：正形同块并存放行（改稿只改一半不直接判红）----
    mixed = _at(1, "Ondernemingen in China en voor uitvoer naar China.")
    ok &= _check("正形同块并存放行", P152.evaluate(ZH, mixed, ROWS, "nl"), [])

    # ---- 守卫：母版块不含锚词不判 ----
    zh_no_anchor = ["第一条本规定自公布之日起施行。"]
    ok &= _check("母版无锚词不判",
                 P152.evaluate(zh_no_anchor, bad_nl, ROWS, "nl"), [])

    # ---- 守卫：未配置语向不判 ----
    ok &= _check("未配置语向跳过", P152.evaluate(ZH, bad_nl, ROWS, "ja"), [])

    # ---- 守卫：错形落在非锚块不判 ----
    shifted = ["无关块", "无关块", "无关块", "Ondernemingen in China produceren dieren."]
    ok &= _check("错形在非锚块不判",
                 P152.evaluate(ZH, shifted, ROWS, "nl"), [])

    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
