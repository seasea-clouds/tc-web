# -*- coding: utf-8 -*-
"""P157：母版写「输出国」，译语不得写成「原产国」

准入名单、注册登记、禁令地区这三件事全都绑在**输出国**（出口国/发运国）上：
禁令地区按「输出国/地区」判定，准入名单按「输出国 + 品种」对照。译语一旦把
「输出国」写成「原产国」（country of origin），读者会按原产地规则去理解，
与实际判定口径正好错位；而「原产地证书」在本体文案里是合法必备单证，
不能一并禁掉。

D-23（《皮张 I 到 IV 级输华，哪级要准入哪级只要注册》，2026-12-11）实测：
hu 全文 11 处把「输出国」写成 `származási ország`（原产国），ms `negara asal`、
he `מדינת המוצא`（原产歧义）、sw `nchi asili`、ka `წარმოშობის ქვეყანა` 同类；
块数、数字锚、术语同现、题录长度全绿，机检 0 报，只有逐语直读才抓出。
D-08 定稿里也有同型旧译（hu `származási ország`、he `מדינת המוצא`），说明
这不是一次性笔误，而是跨篇复发的概念替换。

## 判据口径
只在母版出现「输出国/出口国/输往国」时生效：
  * 母版该块含「原产地」（如「原产地证书」）→ 该块整块跳过，不判；
  * 母版该块写「输出国/出口国」且不含「原产地」，译语同序号块命中本语
    「原产/来源国」词族 → warning，报块号与命中词，提示改用出口国词族。
warning 档：个别语向「原产国」在清关语境里被广义使用，命中须回读母版定性。
词表按语向登记在本文件内（一次实证、逐语可扩），不进 core 与词表访问层。
"""
import re

RULE = "P157"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "D-23（2026-12-11，皮张风险分级 I–IV）回流：母版「输出国与品种落在准入"
          "名单内」讲的是出口国，hu 11 处写成 `származási ország`（原产国），"
          "ms `negara asal`、he `מדינת המוצא`、sw `nchi asili`、ka `წარმოშობის ქვეყანა` "
          "同类；D-08 定稿亦有同型旧译（hu/he），属跨篇复发而非一次性笔误。"
          "原产地规则与出口国口径在准入判定里正好错位，而「原产地证书」是合法"
          "单证不能一并禁。本条按「母版块写输出国且不含原产地 → 译语同块命中本语"
          "原产国词族」判 warning，母版块含「原产地」时整块跳过。",
}

# 母版闸门：出现即视为本篇讲出口国概念
_MASTER_GATE = re.compile(r"输出国|輸出國|出口国|出口國|输往国")
# 母版豁免：该块讲原产地证书
_MASTER_SKIP = re.compile(r"原产地")

# 语向 → 「原产/来源国」词族
_ORIGIN = {
    "en": r"country\s+of\s+origin|origin\s+country|country\s+of\s+provenance",
    "zh": r"原产国|原产国家",
    "ca": r"pa[íi]s\s+d'origen|pa[íi]s\s+de\s+proced[èe]ncia",
    "es": r"pa[íi]s\s+de\s+origen|pa[íi]s\s+de\s+procedencia",
    "fr": r"pays\s+d'origine|pays\s+de\s+provenance",
    "pt": r"pa[íi]s\s+de\s+origem|pa[íi]s\s+de\s+proced[êe]ncia",
    "it": r"paese\s+d'origine|paese\s+di\s+provenienza",
    "de": r"Ursprungsland|Ursprungsstaat|Herkunftsland",
    "nl": r"land\s+van\s+oorsprong|land\s+van\s+herkomst",
    "af": r"land\s+van\s+herkoms|land\s+van\s+oorsprong",
    "da": r"oprindelsesland|herkomstland",
    "sv": r"ursprungsland|h[äa]rkomstland",
    "no": r"opprinnelsesland|herkomstland",
    "fi": r"alkuper[äa]maa",
    "pl": r"kraj\s+pochodzenia|pa[ńn]stwo\s+pochodzenia",
    "cs": r"zem[ěe]\s+p[ůu]vodu|zem[ěe]\s+původu",
    "sk": r"krajina\s+p[ôo]vodu|krajina\s+pôvodu",
    "sl": r"dr[žz]ava\s+porekla|izvorna\s+dr[žz]ava",
    "hr": r"zemlja\s+podrijetla|zemlja\s+porijekla",
    "sr": r"земља\s+порекла|земља\s+поријекла|zemlja\s+porekla",
    "ro": r"[țt]ara\s+de\s+origine|[țt]ara\s+de\s+provenien[țt][ăa]",
    "hu": r"sz[áa]rmaz[áa]si\s+orsz[áa]g|eredet\s+orsz[áa]g",
    "el": r"χ[ώω]ρα\s+καταγωγ[ήη]ς|χ[ώω]ρα\s+προ[έε]λευσης",
    "tr": r"men[şs]e[il]?\s+[üu]lke|men[şs]e\s+[üu]lkesi",
    "ru": r"страна\s+происхождения",
    "uk": r"кра[їi]на\s+походження",
    "bg": r"страна\s+на\s+произход|държава\s+на\s+произход",
    "be": r"кра[іi]на\s+паходжання",
    "ar": r"بلد\s+المنشأ|دولة\s+المنشأ",
    "he": r"מדינת\s+המוצא|ארץ\s+המוצא|ארץ\s+המקור",
    "fa": r"کشور\s+مبدأ|کشور\s+خاستگاه",
    "ur": r"ملک\s+اصل|ملکِ\s+اصل|اصل\s+ملک",
    "hi": r"मूल\s+देश|उद्गम\s+देश",
    "bn": r"উৎস\s+দেশ|মূল\s+দেশ",
    "ta": r"த[ோொ]ற்ற\s+நாடு|மூல\s+நாடு",
    "th": r"ประเทศ\s*ต้นกำเนิด|ประเทศ\s*แหล่งกำเนิด",
    "vi": r"n[ưu][ớo]c\s+xu[ấa]t\s+x[ứu]",
    "id": r"negara\s+asal|negara\s+origin",
    "ms": r"negara\s+asal|negara\s+origin",
    "ka": r"წარმოშობის\s+ქვეყანა|წარმოშობის\s+ქვეყან",
    "az": r"m[əe]n[şs][əe]\s+[öo]lk[əe]si|m[əe]n[şs][əe]\s+[öo]lk[əe]",
    "hy": r"ծագման\s+երկիր|ծագ[մm]ան\s+երկ[րr]",
    "sq": r"vend[^.]{0,12}origjin[ëe]s|vendi\s+i\s+origjin[ëe]s",
    "sw": r"nchi\s+(?:ya\s+)?asili|nchi\s+chanzo",
    "ne": r"मूल\s+देश|उद्गम\s+देश",
    "si": r"මූල\s+රට|සම්භව\s+රට",
    "ja": r"原産国|原産地国",
    "ko": r"원산지|원산국",
}

_PAT = {}
for _lg, _src in _ORIGIN.items():
    try:
        _PAT[_lg] = re.compile(_src, re.I)
    except re.error:
        _PAT[_lg] = re.compile(re.escape(_src), re.I)

# 单证名前缀重叠：本语「原产地证书」的词形以「原产国」词族开头，匹配前先剔掉，
# 否则 D-20 ko「원산지증명서」会被当成「원산지」误报（docstring 已承诺单证名豁免，
# 旧实现只有母版侧豁免，译语侧没有对应剔除）。
_CERT_SRC = {
    "ko": r"원산지\s*증명서|원산지\s*증명",
    "ja": r"原産地\s*証明書",
    "zh": r"原产地\s*证(?:明)?(?:书)?",
}
_CERT = {}


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if not master or not mbody or not _MASTER_GATE.search(mbody):
            continue
        mblocks = _blocks(art, master)
        targets = [i for i, b in enumerate(mblocks)
                   if _MASTER_GATE.search(b) and not _MASTER_SKIP.search(b)]
        if not targets:
            continue
        for lg in art.langs:
            if lg == master:
                continue
            pat = _PAT.get(lg)
            if pat is None:
                continue
            tblocks = _blocks(art, lg)
            if lg not in _CERT:
                src = _CERT_SRC.get(lg)
                _CERT[lg] = re.compile(src) if src else None
            cert = _CERT.get(lg)
            hits = []
            for i in targets:
                if i >= len(tblocks):
                    continue
                tb = tblocks[i]
                if cert is not None:
                    tb = cert.sub(" ", tb)
                found = pat.findall(tb)
                if found:
                    hits.append((i + 1, found[0]))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "母版该块写「输出国（出口国）」，译文用「原产国/来源国」词族 %s"
                 "（%s）——准入名单与禁令地区按输出国判定，应改用本语出口国词族；"
                 "「原产地证书」等单证名不受本条约束"
                 % ("、".join("第%d块「%s」" % (b, s) for b, s in hits[:3]),
                    "、".join(str(b) for b, _s in hits)))
