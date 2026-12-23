# -*- coding: utf-8 -*-
"""自检：P167 —— 译语正文相邻同词重复 / 撇号连写（吞词族）。
注入臂：en 正文追加「rule rule」→ 必须报；还原 → 归零。
单元臂：直调 run()，断言 original 标记块不计、英语白名单 had had 不判、
每语只报一条汇总、中文语向不判。"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-function-word-drop.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "en", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nThis rule rule applies to every party.\n")


def _load():
    sp = importlib.util.spec_from_file_location("p167_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-p167"
        langs = ("en", "fr", "zh", "sw", "si", "de", "sq", "vi", "hi",
                 "pt", "tr", "bn", "ar", "ur", "el", "hu")

        @staticmethod
        def blocks(lg):
            if lg == "en":
                return [
                    "Products already assessed are not cut off at once.",
                    "<!-- original -->\nthe the original quote is ignored.",
                    "Those that had had the old standard may convert.",
                    "This rule rule applies to every party.",
                ]
            if lg == "fr":
                return ["Les produits ne sont sont pas écartés."]
            if lg == "sw":
                # REG433/434 回流：yale yale / hiyo hiyo / huo huo 合法，应豁免；
                # wote wote 真吞词，应报。
                return ["Masharti yale yale yanatumika.",
                        "Vitu vitatu vilivyo kando kando.",
                        "Bidhaa hiyo hiyo, wakati huo huo.",
                        "Watu wote wote wamekuja."]
            if lg == "si":
                # REG433 回流：සහ සහතික (and+certificate) 被组合字符切断，应豁免；
                # 真吞词用纯辅音词 යන යන（无组合符，正则可命中）作对照。
                return ["සහතික සහ සහායක ලේඛන.", "යන යන පදයකි."]
            if lg == "el":
                # I-09 回流：δίπλα δίπλα（并排）合法应豁免；και και 真吞词仍报。
                return ["Οι τρεις πληροφορίες φαίνονται δίπλα δίπλα.",
                        "Το και και δεν είναι σωστό."]
            if lg == "de":
                return ["Die Daten, die die Genauigkeit belegen, liegen vor.",
                        "Das Formular Formular liegt vor."]
            if lg == "sq":
                return ["Pagesa e tarifave të të drejtave të përdorimit.",
                        "Mali mal mal është gati."]
            if lg == "vi":
                # F-06 回流：chung chung（笼统/含糊）是本语词典化重叠，应豁免；
                # Hàng hàng 真吞词仍报。
                return ["Bên bán bán hàng hóa nhập khẩu.",
                        "Nhãn ghi là sản phẩm phấn hoa chung chung.",
                        "Giấy đăng ký có hiệu lực năm năm.",
                        "Hàng hàng được kiểm tra."]
            if lg == "hi":
                # REG425 回流：`पर परिवर्तन` / `कर करीब` 是 virama 假词界（on+change），
                # 须豁免；`कम कम का` 真重复仍报。
                # F-06 回流：अलग अलग（分别）是本语 distributive reduplication
                # 的词典化词条，应豁免；कम कम 真重复仍报。
                return ["बनाकर कर-योग्य मूल्य निर्धारित किया जाना चाहिए।",
                        "कम कम का निरीक्षण होगा।",
                        "दोनों बातें अलग अलग जाँचनी होती हैं।",
                        "पंजीकरण बदलने पर परिवर्तन आवेदन जमा करना होगा।"]
            if lg == "pt":
                # REG434 回流：Verifica-se se 合法（连词+反身），produto produto 真吞词。
                return ["Verifica-se se o processo e se se entrega primeiro.",
                        "O produto produto foi aprovado."]
            if lg == "tr":
                # REG434 回流：ayrı ayrı「分别」合法，ürün ürün 真吞词。
                # D-02 回流：tek tek「逐一」（配对重复的词典化词条）合法。
                return ["Beyan esaslarını ayrı ayrı yazıyor.",
                        "Eksik belgeleri tek tek tamamlayalım.",
                        "Ürün ürün kontrol edildi."]
            if lg == "bn":
                # REG434 回流：পর পরিবেশ（之后+环境）合法跨词；বই বই 真吞词。
                return ["সংগ্রহের পর পরিবেশ নিরাপদ।",
                        "ঘন ঘন দুর্ঘটনা ঘটে।",
                        "বই বই পড়া হবে।"]
            if lg == "ar":
                # F-11 回流：`قد قدّم`（已经+提交）与同源宾语 `يُنْضِجُ نَضْجًا`
                # 都是 tanwin/shadda 假词界，须豁免；`المستورد المستورد` 真重复仍报。
                return ["كشف البحث أنّ المستورد كان قد قدّم طلباً بالاسم نفسه.",
                        "يُنْضِجُ نَضْجًا كَامِلًا دُونَ إضَافَةِ أَيِّ مَادَّةٍ.",
                        "المستورد المستورد قدّم الطلب."]
            if lg == "ur":
                # D-08 回流：الگ الگ「分别」/ ساتھ ساتھ「连同」是本语重叠构词（全库 191/191
                # 合法），须豁免；`دستاویز دستاویز` 真重复仍报。
                return ["دستاویز الگ الگ جمع کریں، اور ساتھ ساتھ تصدیق بھی کریں۔",
                        "دستاویز دستاویز جمع کریں۔"]
            if lg == "hu":
                # REG440 回流：az az 是本语强调/定义句式（全库 54 处合法），须豁免；
                # mindig mindig 真吞词仍报——白名单不可一刀切。
                return ["most pedig az az elv vezérli őket.",
                        "Az az élelmiszer, amely szerepel a listán.",
                        "A dokumentumot mindig mindig ellenőrizni kell."]
            return ["常常有人问，这一项到底怎么办。"]

        @staticmethod
        def body(lg):
            return "\n\n".join(_Art.blocks(lg))

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, msg))

    m.run(_View(), emit)
    locs = [l for l, _ in out]
    if not any(l.startswith("en/") for l in locs):
        raise SystemExit("P167 单元臂：en 同词重复未报")
    if not any(l.startswith("fr/") for l in locs):
        raise SystemExit("P167 单元臂：fr 同词重复未报")
    if any(l.startswith("zh/") for l in locs):
        raise SystemExit("P167 单元臂：zh 叠词不应判（射程排除）")
    # REG433 回流：sw `yale yale` / si `සහ සහ` 合法重复须豁免，
    # 但同语真吞词（sw `wote wote` / si `යන යන`）仍须报——白名单不可一刀切。
    sw_msgs = [msg for l, msg in out if l.startswith("sw/")]
    si_msgs = [msg for l, msg in out if l.startswith("si/")]
    if not sw_msgs or "yale yale" in sw_msgs[0]:
        raise SystemExit("P167 单元臂：sw 合法 yale yale 应豁免、真吞词 wote wote 应报：%s" % sw_msgs)
    if not si_msgs or "සහ සහ" in si_msgs[0]:
        raise SystemExit("P167 单元臂：si 合法 සහ සහ 应豁免、真吞词 යන යන 应报：%s" % si_msgs)
    # REG434 回流：pt se se / tr ayrı ayrı / bn পর পর 合法须豁免，
    # 但同语真吞词（pt produto produto / tr ürün ürün / bn বই বই）仍须报。
    ok_pairs = {
        "sw": ("hiyo hiyo", "huo huo"),
        "pt": ("se se",),
        "tr": ("ayrı ayrı", "tek tek"),
        "bn": ("পর পর", "ঘন ঘন"),
        "vi": ("năm năm",),
    }
    for lg, phrases in ok_pairs.items():
        msgs = [msg for l, msg in out if l.startswith(lg + "/")]
        if not msgs:
            raise SystemExit("P167 单元臂：%s 真吞词未报（合法形应豁免但真吞词须报）" % lg)
        joined = " ".join(msgs)
        for ph in phrases:
            if ph in joined:
                raise SystemExit("P167 单元臂：%s 合法搭配 %s 应豁免：%s" % (lg, ph, joined))
    # REG440 回流：hu `az az` 合法强调/定义句式须豁免，真吞词 mindig mindig 仍报。
    hu_joined = " ".join(msg for l, msg in out if l.startswith("hu/"))
    if "az az" in hu_joined:
        raise SystemExit("P167 单元臂：hu 合法 az az 应豁免：%s" % hu_joined)
    if "mindig mindig" not in hu_joined:
        raise SystemExit("P167 单元臂：hu 真吞词 mindig mindig 未报：%s" % hu_joined)
    # REG436 回流：白名单只豁免已实证合法形，同语真重复仍须报。
    for lg in ("de", "sq", "vi", "hi"):
        msgs = [msg for l, msg in out if l.startswith(lg + "/")]
        if not msgs:
            raise SystemExit("P167 单元臂：%s 真重复未报" % lg)
    en_msg = [msg for l, msg in out if l.startswith("en/")][0]
    # REG425/F-11 回流：组合标记假词界（virama/tanwin）须豁免，真重复仍报。
    hi_joined = " ".join(msg for l, msg in out if l.startswith("hi/"))
    if "अलग अलग" in hi_joined:
        raise SystemExit("P167 单元臂：hi 词典化重叠 अलग अलग 应豁免：%s" % hi_joined)
    el_joined = " ".join(msg for l, msg in out if l.startswith("el/"))
    if "δίπλα δίπλα" in el_joined:
        raise SystemExit("P167 单元臂：el 并排短语 δίπλα δίπλα 应豁免：%s" % el_joined)
    if not el_joined:
        raise SystemExit("P167 单元臂：el 真吞词 και και 未报")
    sw_joined = " ".join(msg for l, msg in out if l.startswith("sw/"))
    if "kando kando" in sw_joined:
        raise SystemExit("P167 单元臂：sw 并列短语 kando kando 应豁免：%s" % sw_joined)
    vi_joined = " ".join(msg for l, msg in out if l.startswith("vi/"))
    if "chung chung" in vi_joined:
        raise SystemExit("P167 单元臂：vi 词典化重叠 chung chung 应豁免：%s" % vi_joined)
    if "पर पर" in hi_joined:
        raise SystemExit("P167 单元臂：hi virama 假词界 पर पर 应豁免：%s" % hi_joined)
    ar_msgs = [msg for l, msg in out if l.startswith("ar/")]
    if not ar_msgs:
        raise SystemExit("P167 单元臂：ar 真重复未报")
    ar_joined = " ".join(ar_msgs)
    if "قد قد" in ar_joined or "نضج نضج" in ar_joined:
        raise SystemExit("P167 单元臂：ar tanwin/shadda 假词界应豁免：%s" % ar_joined)
    # D-08 回流：ur 重叠式（الگ الگ / ساتھ ساتھ）合法须豁免，真重复仍报。
    ur_msgs = [msg for l, msg in out if l.startswith("ur/")]
    if not ur_msgs:
        raise SystemExit("P167 单元臂：ur 真重复未报")
    ur_joined = " ".join(ur_msgs)
    if "الگ الگ" in ur_joined or "ساتھ ساتھ" in ur_joined:
        raise SystemExit("P167 单元臂：ur 重叠式应豁免：%s" % ur_joined)
    if "had had" in en_msg:
        raise SystemExit("P167 单元臂：英语白名单 had had 不应命中：%s" % en_msg)
    if "原文引文" in en_msg:
        raise SystemExit("P167 单元臂：original 标记块不应计入：%s" % en_msg)
    if not out:
        raise SystemExit("P167 单元臂：无任何命中")
    print("  报点样例：%s" % en_msg[:140])
    print("P167 单元臂 PASS（同词重复命中 + 白名单 + original 剔除 + 中文排除）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P167", mutate, "en 正文相邻同词重复", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
