# -*- coding: utf-8 -*-
"""自检臂：P155 母版无费用语义时，译文不得引入仓储租费/成本措辞。

形态 B（自带 main()，PASS/FAIL 输出）：stub 视图直调插件 run()，不依赖
官方尺夹具——本条判据的事实来源是「母版 + 某一译语块」两件工件，stub 即可
精确构造，比注入真实稿件更能把正负向对照钉死。

断言面：
①正向：D-08 实测 10 个语向的原始错译（es/fr/pt/th/hi/pl/ms/ka/he/nl）各报 1 条；
②负向（母版谈费用）：母版写「仓储费用」→ 同一错译 0 条（整条跳过）；
③负向（译语本来就干净）：母版干净 + 译语写「仓储与转运」层表述 → 0 条；
④射程：母版缺失（单语）→ 0 条，不误伤单语包。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "text-storage-cost-leak.py",
         _HERE.parent / "plugin" / "text-storage-cost-leak.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P155 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P155_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH_CLEAN = ("灰皮与浸酸皮进境，四样材料齐了再发货。\n\n"
            "船期已经排定，后面的仓储和转运全乱了。")
ZH_COST = ("灰皮与浸酸皮进境，四样材料齐了再发货。\n\n"
           "船期已经排定，后面的仓储费用和转运全乱了。")


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, langs, bodies):
        self.langs = langs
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


def _hits(langs, bodies):
    out = []
    M.run(_View(_Art(langs, bodies)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P155"]


POS = {
    "es": "La escala ya estaba fijada y el almacenamiento y el transporte se "
          "desordenaron; los costes de almacenamiento se dispararon.",
    "fr": "L'escale était déjà fixée et le stockage comme le transport se sont "
          "désorganisés ; les frais de stockage ont explosé.",
    "pt": "A escala já estava fixada e a armazenagem e o transporte se "
          "desorganizaram; os custos de armazenagem dispararam.",
    "th": "ตารางเรือถูกกำหนดไว้แล้ว การจัดเก็บและการขนส่งวุ่นวาย ค่าเช่าคลังเพิ่มขึ้น",
    "hi": "जहाज़ का कार्यक्रम तय था, भंडारण और ढुलाई बिगड़ गई, भंडारण शुल्क बढ़ गया।",
    "pl": "Termin statku był już ustalony, a magazynowanie i transport się "
          "rozsypały; koszty magazynowania wzrosły.",
    "ms": "Jadual kapal sudah ditetapkan, penyimpanan gudang dan pengangkutan "
          "terganggu, sewa gudang meningkat.",
    "ka": "გემის გრაფიკი უკვე დაფიქსირდა, საწყობში შენახვა და გადაზიდვა "
          "აირია, საწყობის ქირა გაიზარდა.",
    "he": "לוח האונייה כבר נקבע, האחסון וההובלה התבלבלו, דמי האחסון עלו.",
    "nl": "De vaarplanning lag al vast en de opslag en het transport raakten "
          "ontregeld; de opslagkosten liepen op.",
}

NEG = {
    "es": "La escala ya estaba fijada y el almacenamiento y el transporte se "
          "desordenaron por completo.",
    "fr": "L'escale était déjà fixée et le stockage comme le transport se sont "
          "désorganisés.",
    "pt": "A escala já estava fixada e a armazenagem e o transporte se "
          "desorganizaram.",
    "th": "ตารางเรือถูกกำหนดไว้แล้ว การจัดเก็บและการขนส่งวุ่นวายไปหมด",
    "hi": "जहाज़ का कार्यक्रम तय था, भंडारण और ढुलाई पूरी तरह बिगड़ गई।",
    "pl": "Termin statku był już ustalony, a magazynowanie i transport się "
          "rozsypały.",
    "ms": "Jadual kapal sudah ditetapkan, penyimpanan gudang dan pengangkutan "
          "terganggu sepenuhnya.",
    "ka": "გემის გრაფიკი უკვე დაფიქსირდა, საწყობში შენახვა და გადაზიდვა აირია.",
    "he": "לוח האונייה כבר נקבע, האחסון וההובלה התבלבלו לגמרי.",
    "nl": "De vaarplanning lag al vast en de opslag en het transport raakten "
          "ontregeld.",
}


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    # ①正向：10 个实测语向各 1 条
    for lg, body in POS.items():
        chk("正向 %s 仓储租费措辞" % lg,
            len(_hits(["zh", lg], {"zh": ZH_CLEAN, lg: body})), 1)

    # ②负向：母版谈费用 → 跳过
    for lg, body in POS.items():
        chk("负向 母版含费用 %s" % lg,
            len(_hits(["zh", lg], {"zh": ZH_COST, lg: body})), 0)

    # ③负向：译语干净
    for lg, body in NEG.items():
        chk("负向 译语无费用词 %s" % lg,
            len(_hits(["zh", lg], {"zh": ZH_CLEAN, lg: body})), 0)

    # ④射程：单语（无母版）+ 含费用词也不判
    chk("射程 单语无母版",
        len(_hits(["nl"], {"nl": POS["nl"]})), 0)

    # ⑤负向：母版写「冷库费按天算」（E-02 实证）→ 整条跳过，ko/pt 费用词不误报
    ZH_COLD = ("一箱玻璃罐装的醋腌凤尾鱼摆在抽样台上。\n\n"
               "货压在监管仓里等着，冷库费按天算。")
    for lg, body in (("ko", "제품은 감독 창고에서 대기하며 창고료가 날마다 쌓인다."),
                     ("pt", "A mercadoria espera em armazém vigiado e as taxas de "
                            "armazenagem acumulam-se dia após dia.")):
        chk("负向 母版含冷库费 %s" % lg,
            len(_hits(["zh", lg], {"zh": ZH_COLD, lg: body})), 0)

    if fails:
        print("FAIL P155 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P155 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
