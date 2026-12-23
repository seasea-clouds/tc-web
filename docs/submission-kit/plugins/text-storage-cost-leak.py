# -*- coding: utf-8 -*-
"""P155：母版不写费用，译语不得引入「仓储租费/成本」类措辞

对外文案不写费用话题（与 R03 不写报价同源，但 R03 只认货币符号、货币码与
金额，认不出「仓租 / 仓储费 / 库房租金」这类**无金额的费用话题**）。

D-08（《灰皮与浸酸皮进境，四样材料齐了再发货》，2026-12-11）实测：母版
「后面的仓储和转运全乱了」只写作业被打乱，译文却把仓库作业写成钱了——
es «costes de almacenamiento»、fr «frais de stockage»、pt «custos de
armazenagem»、th «ค่าเช่าคลัง»、hi «भंडारण शुल्क»、pl «koszty magazynowania»、
ms «sewa gudang»、ka «საწყობის ქირა»、he «דמי האחסון»、nl/da/de 同类；
R03 全绿（无货币符号、无金额），机检 0 报，靠 48 语直读才逐条抓出。

## 判据口径
只在**母版无费用语义**时生效：
  * 母版（master 语向）全文命中中文费用族（费用/成本/收费/租/价/预算/…）
    → 本篇本就谈费用，整条跳过，不判任何语向；
  * 母版干净时，任一译语块命中本语「仓储 + 租费/成本」复合形 → warning，
    报块号与命中词，便于直读改回「仓储与转运被打乱」的作业层表述。

warning 档：极少数稿件母版把费用写在图注/参考文献里而正文没写，会命中；
命中须人工看一眼母版上下文定性，不阻断交付。
"""
import re

RULE = "P155"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "D-08（2026-12-11，灰皮与浸酸皮进境）回流：母版只写「仓储和转运全乱了」，"
          "10 个语向把仓库作业译成租金/仓储费（es costes de almacenamiento、fr frais "
          "de stockage、pt custos de armazenagem、th ค่าเช่าคลัง、hi भंडारण शुल्क、"
          "pl koszty magazynowania、ms sewa gudang、ka საწყობის ქირა、he דמי האחסון、"
          "nl opslagkosten 同类），费用话题是红线，而 R03 只认货币符号/货币码/金额，"
          "这三类都没有，机检 0 报。本条按「母版无费用语义族 + 译语出现本语仓储租费"
          "复合形」判，warning：母版可能把费用写在图注里，命中须回读母版定性；"
          "母版本身谈费用时整条跳过，避免把合法的费用段落判红。"
          "词表按语向登记在本文件内（一次实证、逐语可扩），不进 core 与词表访问层。",
}

# 母版费用语义族：出现即视为「本篇谈费用」，整条跳过
# E-02（2026-12-11）实证：母版写「冷库费按天算」，而旧闸门只认「费用/仓储费/价格」，
# 单字「费」不在表内 → 闸门不触发，ko「창고료」、pt「taxas de armazenagem」被误报。
_MASTER_COST = re.compile(
    r"费用|成本|收费|租|价|预算|开销|开支|资费|花费|仓储费|价格|报价"
    r"|冷库费|滞箱费|堆存费|货值")

# 语向 → 「仓储 + 租费/成本」复合形（insight/regulation 通用）
_COST = {
    "en": r"storage\s+(?:costs?|fees?|charges?|rent)|warehouse\s+rent"
          r"|cost\s+of\s+storage",
    "ca": r"costos?\s+d'emmagatzematge|despeses\s+d'emmagatzematge"
          r"|lloguer\s+del\s+dip[òo]sit",
    "es": r"cost[eo]s?\s+de\s+almacen\w+|gastos?\s+de\s+almacen\w+"
          r"|alquiler\s+del\s+almac[eé]n",
    "fr": r"frais\s+de\s+stockage|co[uû]ts?\s+de\s+stockage"
          r"|frais\s+d'entreposage|loyer\s+de\s+l'entrep[oô]t",
    "pt": r"custos?\s+de\s+armazenagem|custos?\s+de\s+armazenamento"
          r"|aluguel\s+do\s+armaz[eé]m|taxas?\s+de\s+armazenagem",
    "it": r"costi\s+di\s+magazzinaggio|spese\s+di\s+stoccaggio"
          r"|canone\s+di\s+magazzino",
    "de": r"Lagerkosten|Lagergeb[üu]hr\w*|Lagerungsgeb[üu]hr\w*"
          r"|Miete\s+f[üu]r\s+das\s+Lager",
    "nl": r"opslagkosten|kosten\s+voor\s+opslag|huur\s+van\s+de\s+opslag",
    "af": r"bergingskoste|pakhuishuur|koste\s+van\s+berging",
    "da": r"lageromkostning\w*|opbevaringsomkostning\w*"
          r"|leje\s+af\s+lageret",
    "sv": r"lagringskostnad\w*|kostnad\w*\s+f[öo]r\s+lagring"
          r"|hyra\s+f[öo]r\s+lagret",
    "no": r"lagringskostnad\w*|kostnad\w*\s+for\s+lagring"
          r"|leie\s+av\s+lageret",
    "fi": r"varastointikustannus\w*|varastointimaksu\w*|varaston\s+vuokra",
    "pl": r"koszty\s+magazynowania|op[łl]at\w*\s+magazynow\w+"
          r"|czynsz\s+magazynowy",
    "cs": r"n[áa]klady\s+na\s+skladov[áa]n[íi]|skladovac[íi]\s+poplatky"
          r"|n[áa]jem\s+skladu",
    "sk": r"n[áa]klady\s+na\s+skladovanie|skladovac[íi]\s+poplatky"
          r"|n[áa]jom\s+skladu",
    "sl": r"stro[šs]ki\s+skladi[šs][čc]enja|pristojbina\s+za\s+skladi[šs][čc]enje"
          r"|najem\s+skladi[šs][čc]a",
    "hr": r"tro[šs]kovi\s+skladi[šs]tenja|naknada\s+za\s+skladi[šs]tenje"
          r"|najam\s+skladi[šs]ta",
    "sr": r"трошкови\s+складиштења|накнада\s+за\s+складиштење"
          r"|најам\s+складишта",
    "bg": r"разходи\s+за\s+съхранение|такс[аи]\s+за\s+склад|наем\s+на\s+склад",
    "ro": r"costurile?\s+de\s+depozitare|cheltuieli\s+de\s+depozitare"
          r"|chiria\s+depozitului",
    "hu": r"t[áa]rol[áa]si\s+k[öo]lts[ée]g\w*|rakt[áa]rd[íi]j"
          r"|t[áa]rol[áa]si\s+d[íi]j",
    "el": r"κ[όο]στο[ςυ]\s+αποθ[ήη]κευσης|[εέ]ξοδα\s+αποθ[ήη]κευσης"
          r"|ενο[ίι]κιο\s+αποθ[ήη]κης",
    "ru": r"стоимость\s+хранения|расходы\s+на\s+хранение|аренда\s+склада"
          r"|плата\s+за\s+хранение",
    "uk": r"варт[іi]сть\s+збер[іi]гання|витрати\s+на\s+збер[іi]гання"
          r"|оренда\s+складу|плата\s+за\s+збер[іi]гання",
    "be": r"кошт\s+захоўвання|расходы\s+на\s+захоўванне|арэнда\s+склада"
          r"|плата\s+за\s+захоўванне",
    "tr": r"depolama\s+(?:maliyeti|ücreti|masraf[ıi]|bedeli)|depo\s+kiras[ıi]",
    "az": r"saxlama\s+x[əe]rci|anbar\s+kiray[əe]si|saxlama\s+haqq[ıi]",
    "ka": r"საწყობის\s+ქირა|შენახვის\s+ხარჯ\w*|საწყობის\s+ხარჯ\w*",
    "hy": r"պահեստավորման\s+ծախս\w*|պահեստի\s+վարձ\w*",
    "he": r"דמי\s+האחסון|עלויות\s+אחסון|שכר\s+אחסון|עלות\s+האחסון",
    "ar": r"تكاليف\s+التخزين|رسوم\s+التخزين|إيجار\s+المخزن|أجرة\s+التخزين",
    "fa": r"هزینه\s+نگهداری|هزینه‌های\s+انبار|اجاره\s+انبار",
    "ur": r"ذخیرے\s+کا\s+خرچ|گودام\s+کا\s+کرایہ|اسٹوریج\s+چارجز",
    "hi": r"भंडारण\s+(?:शुल्क|खर्च|लागत)|गोदाम\s+का\s+किराया",
    "bn": r"সংরক্ষণ\s+(?:ফি|খরচ|ব্যয়)|গুদাম\s+ভাড়া",
    "ne": r"भण्डारण\s+(?:शुल्क|खर्च|लागत)|गोदाम\s+भाडा",
    "si": r"ගබඩා\s+කුලිය|ගබඩා\s+ගාස්තුව|ගබඩා\s+වියදම",
    "ta": r"சேமிப்புக்\s*கட்டணம்|கிடங்கு\s*வாடகை|சேமிப்பு\s*செலவு",
    "th": r"ค่าเช่าคลัง|ค่าจัดเก็บ|ค่าเก็บสินค้า|ค่าสถานที่เก็บ",
    "vi": r"chi\s+ph[íi]\s+lưu\s+kho|ph[íi]\s+lưu\s+kho|tiền\s+thuê\s+kho",
    "id": r"biaya\s+penyimpanan|sewa\s+gudang|ongkos\s+penyimpanan",
    "ms": r"sewa\s+gudang|kos\s+penyimpanan|bayaran\s+penyimpanan",
    "sw": r"gharama\s+za\s+uhifadhi|kodi\s+ya\s+ghala",
    "ja": r"保管料|倉庫費用|保管費用|倉庫賃料|倉庫コスト",
    "ko": r"보관료|창고\s*비용|창고료|보관\s*비용",
}

_PAT = {lg: re.compile(p, re.I) for lg, p in _COST.items()}


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if not master or not mbody:
            continue
        if _MASTER_COST.search(mbody):
            continue                        # 母版本身谈费用，整条跳过
        for lg in art.langs:
            if lg == master:
                continue
            pat = _PAT.get(lg)
            if pat is None:
                continue
            hits = []
            for bi, blk in enumerate(_blocks(art, lg), 1):
                m = pat.search(blk)
                if m:
                    hits.append((bi, m.group(0)))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "母版无费用语义，译文引入仓储租费/成本措辞：%s（共 %d 处）"
                 "——费用是红线，仓库作业请按母版写「仓储与转运」层表述"
                 % ("；".join("第%d块 «%s»" % (b, s) for b, s in hits[:4]),
                    len(hits)))
