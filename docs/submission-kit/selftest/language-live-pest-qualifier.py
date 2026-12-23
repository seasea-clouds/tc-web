# -*- coding: utf-8 -*-
"""自检：R49 —— 第三档「其他检疫性有害生物」必须带「活体」限定

纯函数直测：正例（母版双触发、译文缺活体词形）必须报红；反例（母版缺一侧、
英文声明块、无词形语向、块数不一致、译文已带活体词形）必须不红。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location(
    "r49", KIT / "plugins" / "language-live-pest-qualifier.py")
R49 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R49)

TRIGGER = "如发现中方关注的检疫性有害生物或其他检疫性有害生物活体，则退回销毁。"
LIVE_FORMS = {"en": "live", "de": "lebend", "fr": "viv"}


# 历史误报复现 fixture：REG355 第 51 块 10 语真实片段（2026-12-03 归档）。
# 修复前旧归一化路径对这些片段误报「缺活体限定」；修复后必须全绿（已带本语活体词形）。
REAL_FIXTURES = {
    "bn": ("জীবিত|জীবন্ত", "(3)চীনা পক্ষের উদ্বেগের সংগরোধী কীট বা অন্যান্য সংগরোধী কীটের জীবন্ত অবস্থা, অথবা উদ্ভিদ অবশেষ, মাটি ইত্যাদি পাওয়া গেলে চালানটি ফেরত, ধ্বংস বা সংগরোধ কীটনাশক চিকিৎসা করা হবে."),
    "cs": ("živ", "(3) Zjistí-li se živí jedinci karanténního škůdce, kterým se zabývá čínská strana, nebo jiného karanténního škůdce, případně rostlinné zbytky, půda apod., zásilka se vrátí, zničí nebo podrobí karanténnímu ošetření proti škůdcům."),
    "fi": ("elävi", "(3)Jos löytyy eläviä yksilöitä Kiinan puolen huomioon ottamista karanteenituholaisista tai muita eläviä karanteenituholaisia, tai löytyy kasvijätteitä, maata tms., erä palautetaan, hävitetään tai käsitellään karanteenitorjunnalla tuholaisia vastaan."),
    "hr": ("živ", "(3)Ako se utvrde živi karantenski štetnici od interesa za kinesku stranu ili drugi živi karantenski štetnici, ili biljni ostaci, tlo i slično, pošiljka se vraća, uništava ili podvrgava karantenskom tretmanu suzbijanja štetnika."),
    "hu": ("élő", "(3)Ha a kínai fél által aggályosnak tekintett karanténkártevőt vagy más karanténkártevő élő példányát, illetve növényi maradványt, talajt vagy hasonlókat észlelnek, a tétel visszaküldendő, megsemmisítendő vagy növény-egészségügyi kártevő-mentesítő kezelésnek vetendő alá."),
    "ko": ("살아\\s*있|활체|활개체|생체", "(3) 중국 측이 우려하는 검역성 유해생물 기타 검역성 유해생물의 살아 있는 개체, 또는 식물 잔해, 흙 등이 발견되면 해당 화물을 반송, 폐기 또는 검역 제해 처리한다."),
    "pl": ("żyw", "(3) W przypadku stwierdzenia żywych osobników szkodnika kwarantannowego będącego przedmiotem uwagi strony chińskiej lub innych szkodników kwarantannowych, albo resztek roślinnych, gleby itp., partię tę zwraca się, niszczy lub poddaje kwarantannowemu zwalczaniu szkodników."),
    "sk": ("živ", "(3) Ak sa zistia živé jedince karanténneho škodcu, ktorým sa zaoberá čínska strana, alebo iného karanténneho škodcu, prípadne rastlinné zvyšky, pôda a pod., zásielka sa vráti, zničí alebo podrobí karanténnemu ošetreniu proti škodcom."),
    "sl": ("živ", "(3) Če se ugotovijo živi osebki karantenskega škodljivega organizma, ki je predmet zanimanja kitajske strani, ali drugega karantenskega škodljivega organizma, oziroma rastlinski ostanki, zemlja itd., se pošiljka vrne, uniči ali podvrže karantenski obdelavi za odpravo škodljivih organizmov."),
    "vi": ("sống", "(3) Nếu phát hiện sinh vật gây hại kiểm dịch mà phía Trung Quốc quan tâm hoặc sinh vật gây hại kiểm dịch khác còn sống, hoặc tàn dư thực vật, đất, lô hàng bị trả về, tiêu hủy hoặc xử lý diệt trừ dịch hại kiểm dịch."),
}


def _run(lg, tblocks, mblocks, forms=None):
    return R49.evaluate(lg, tblocks, mblocks, forms or LIVE_FORMS)


def _direct():
    ok = True

    # 正例 1：en 译文缺 live 限定 → 报红
    pos_en = _run("en",
                  ["Other quarantine pests were found in this consignment."],
                  [TRIGGER])
    want = len(pos_en) == 1
    print("  %-4s 正例 en 缺活体词形报红：%s" % ("OK" if want else "FAIL", pos_en))
    ok &= want

    # 正例 2：de 译文缺 lebend → 报红
    pos_de = _run("de",
                  ["Andere Quarantäneschädlinge wurden festgestellt."],
                  [TRIGGER])
    want = len(pos_de) == 1
    print("  %-4s 正例 de 缺活体词形报红：%s" % ("OK" if want else "FAIL", pos_de))
    ok &= want

    # 反例 1：母版只含「其他检疫性有害生物」不含「活体」→ 不判
    neg_pest = _run("en", ["Other quarantine pests found."],
                    ["如发现其他检疫性有害生物，则处理。"])
    print("  %-4s 反例 母版缺「活体」不报：%s" % ("OK" if not neg_pest else "FAIL", neg_pest))
    ok &= not neg_pest

    # 反例 2：母版只含「活体」不含第三档 → 不判
    neg_live = _run("en", ["Live pests found."],
                    ["检出活体有害生物，除害处理。"])
    print("  %-4s 反例 母版缺第三档不报：%s" % ("OK" if not neg_live else "FAIL", neg_live))
    ok &= not neg_live

    # 反例 3：英文合规声明块豁免（即便缺 live 词形）
    neg_decl = _run("en",
                    ["This consignment complies with the relevant "
                     "phytosanitary requirements of China."],
                    [TRIGGER])
    print("  %-4s 反例 英文声明块豁免：%s" % ("OK" if not neg_decl else "FAIL", neg_decl))
    ok &= not neg_decl

    # 反例 4：语向无活体词形表项 → 跳过不误报
    neg_none = _run("sw", ["Wadudu wengine wa karantini."], [TRIGGER], forms={})
    print("  %-4s 反例 无词形语向跳过：%s" % ("OK" if not neg_none else "FAIL", neg_none))
    ok &= not neg_none

    # 反例 5：译文已带活体词形 → 不报
    neg_good = _run("fr", ["Autres ravageurs vivants trouvés."], [TRIGGER])
    print("  %-4s 反例 译文已带活体词形：%s" % ("OK" if not neg_good else "FAIL", neg_good))
    ok &= not neg_good

    # 反例 6：块数与母版不一致 → 跳过对齐
    neg_mis = _run("en", ["only one block", "second block"], [TRIGGER])
    print("  %-4s 反例 块数不一致跳过：%s" % ("OK" if not neg_mis else "FAIL", neg_mis))
    ok &= not neg_mis

    return ok




def _direct_real_fixtures():
    """历史误报 10 语真实片段反例：译文已带本语活体词形，修复后必须不报。"""
    ok = True
    for lg, (form, block) in REAL_FIXTURES.items():
        forms = dict(LIVE_FORMS)
        forms[lg] = form
        got = _run(lg, [block], [TRIGGER], forms=forms)
        want = not got
        print("  %-4s 反例(真实片段) %s 已带活体词形不报：%s"
              % ("OK" if want else "FAIL", lg, got))
        ok &= want
    return ok

def main():
    good = _direct() and _direct_real_fixtures()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if good else "FAIL"))
    return 0 if good else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])

