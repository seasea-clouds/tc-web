# -*- coding: utf-8 -*-
"""自检臂：P159 母版「糟」不得译成酒糟/酒泥（wine+lees）或麸糠（bran）。

形态 B（自带 main()，PASS/FAIL）：stub 视图直调插件 run()，事实来源只有
「母版块 + 译语块」两件工件，stub 可精确构造正负向对照。

断言面：
①正向 wine-lees：E-02 实测 15 语各 1 条；
②正向 bran：E-02 实测 17 语各 1 条；
③负向：译语已改为「发酵谷物／米醪」类词形 → 0 条；
④负向：母版该块不含「糟」（只写盐渍、醉）→ 0 条，整条不判；
⑤射程：无母版（单语包）→ 0 条，不误伤。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SELF = Path(__file__).resolve()
_CAND = [_HERE.parent / "text-pickle-medium-collapse.py",
         _HERE.parent / "rules" / "text-pickle-medium-collapse.py",
         _HERE.parent / "plugins" / "text-pickle-medium-collapse.py"]
_PLUG = next((p for p in _CAND if p.exists() and p.resolve() != _SELF), None)
if _PLUG is None:
    raise SystemExit("P159 自检臂定位不到插件")
_spec = importlib.util.spec_from_file_location("P159_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH = ("盐渍、糟、醉这三种介质都属于腌制。醋、盐和酒只是介质，不构成加热。")
ZH_NOZAO = ("盐渍、醉这两种介质都属于腌制。醋、盐和酒只是介质，不构成加热。")


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, bodies):
        self.langs = list(bodies)
        self._b = bodies
        self.master_lang = "zh" if "zh" in bodies else None
        self.master_body = bodies.get("zh", "")

    def body(self, lg):
        return self._b.get(lg, "")

    def blocks(self, lg):
        return [b.strip() for b in (self._b.get(lg, "")).split("\n\n") if b.strip()]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(bodies):
    out = []
    M.run(_View(_Art(bodies)), lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P159"]


LEES_POS = {
    "ca": "El curat amb pòsits de vi i el curat amb vi són adobs.",
    "es": "El curado con borras de vino y el curado con vino son adobos.",
    "fr": "Le marinage aux lies de vin et le marinage au vin sont des marinades.",
    "de": "Einlegen in Reisweintreber und Einlegen in Wein sind Marinaden.",
    "pt": "A cura em borras de vinho e a cura em vinho são marinadas.",
    "nl": "Wecken in rijstwijnmoer en marineren in wĳn zijn marinades.",
    "pl": "Marynowanie w osadzie z wina ryżowego i w winie to marynaty.",
    "ru": "Выдержка в винной гуще и винное маринование — это маринады.",
    "uk": "Витримка у винній гущі та винне маринування — це маринади.",
    "be": "Вытрымка ў рысавым вінным асадку і віннае марынаванне — марынады.",
    "bg": "Ферментацията във винена утайка и виното са маринати.",
    "he": "כבישה בשמרי יין וכבישה ביין הן כבישות.",
    "fa": "خواباندن در تفاله شراب و خواباندن در شراب از روش‌های تخمیر است.",
    "ka": "ღვინის ჭაჭითა და ღვინით დამუშავება მარინადია.",
    "tr": "Şarap tortusunda bekletme ve şarapta bekletme bir marine yöntemidir.",
}

BRAN_POS = {
    "id": "Fermentasi dalam dedak dan perendaman dalam arak adalah pengawetan.",
    "ms": "Fermentasi dalam dedak dan perapan dalam arak ialah pengawetan.",
    "af": "Fermentering in semels en in wyn is 'n pekelmetode.",
    "bg": "Ферментация в трици и във вино е мариноване.",
    "el": "Η ζύμωση σε πίτυρο και σε κρασί είναι μαρινάδα.",
    "ro": "Fermentare în tărâțe și în vin este o marinare.",
    "hu": "A korpában erjesztés és a borban érlelés savanyítás.",
    "hr": "Fermentacija u mekinjama i u vinu je marinada.",
    "sr": "Ферментација у мекињама и у вину је маринада.",
    "sl": "Fermentacija v otrobih in v vinu je marinada.",
    "sq": "Fermentim në krunde dhe në verë është marinadë.",
    "ta": "தவிடில் புளிப்பேற்றமும் மதுவில் ஊறவைப்பும் ஊறுகாய் ஆகும்.",
    "hi": "भूसी में खमीरा और शराब में डुबोना मैरिनेड है।",
    "ne": "भुसको फर्मेन्टेसन र रक्सीमा राख्ने म्यारिनेड हो।",
    "si": "දුහුල් තුළ පැසවීම සහ මත්පැන තුළ තැබීම මැරිනේඩ් වේ.",
    "hy": "Թեփի մեջ խմորումը և գինու մեջ պահելը մարինադ է։",
    "az": "Kəpəkdə fermentasiya və şərabda saxlama marinaddır.",
    "th": "การหมักในรำและการดองในเหล้าเป็นวิธีหมักดอง",
    "bn": "ভুসিতে গাঁজন এবং মদে ভিজিয়ে রাখা মেরিনেড।",
}

NEG = {
    "ca": "La fermentació amb pòsits de cereal i la maceració en vi són adobs.",
    "es": "El curado con grano fermentado y el curado con vino son adobos.",
    "fr": "Le marinage au grain fermenté et le marinage au vin sont des marinades.",
    "de": "Einlegen in vergorenes Getreide und Einlegen in Wein sind Marinaden.",
    "id": "Perendaman dalam ampas beras terfermentasi dan dalam arak adalah pengawetan.",
    "hu": "Az erjesztett gabonapépben érlelés és a borban érlelés savanyítás.",
    "ru": "Выдержка в ферментированном зерне и винное маринование — это маринады.",
    "he": "כבישה במצע תבואה מותסס וכבישה ביין הן כבישות.",
    "ka": "დადუღებულ მარცვლეულში და ღვინოში ჩადება მარინადია.",
    "fa": "خواباندن در دانه تخمیرشده و خواباندن در شراب از روش‌های تخمیر است.",
    "si": "පැසුණු ධාන්‍ය පිටි තුළ තැබීම සහ මත්පැන තුළ තැබීම මැරිනේඩ් වේ.",
    "th": "การหมักในกากข้าวและการดองในเหล้าเป็นวิธีหมักดอง",
}


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    for lg, body in LEES_POS.items():
        chk("正向 wine-lees %s" % lg, len(_hits({"zh": ZH, lg: body})), 1)

    for lg, body in BRAN_POS.items():
        chk("正向 bran %s" % lg, len(_hits({"zh": ZH, lg: body})), 1)

    for lg, body in NEG.items():
        chk("负向 已改发酵谷物 %s" % lg, len(_hits({"zh": ZH, lg: body})), 0)

    for lg in ("ca", "es", "fr", "id", "th"):
        body = LEES_POS.get(lg) or BRAN_POS.get(lg)
        chk("负向 母版无糟 %s" % lg, len(_hits({"zh": ZH_NOZAO, lg: body})), 0)

    chk("射程 单语无母版", len(_hits({"nl": LEES_POS["nl"]})), 0)

    if fails:
        print("FAIL P159 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P159 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
