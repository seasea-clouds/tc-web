# -*- coding: utf-8 -*-
"""R40：解读段「附件模板按官方原文下载」整句漏译

REG298 47 语审计实测：中文 B03 末句「附件模板按官方原文下载」在 30+ 语向
整句缺失，装配后块结构、字数、P21-P27 全部正常，机检无感。本条以中文母版
中含「附件」+「模板」的块为锚，逐语同块序检查「模板」与「官方/原文/下载」
两类语义是否同时在场；缺任一类即报 error。

只在该锚块存在时启用，因此不误伤没有附件模板句的法规。
"""
RULE = "R40"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG298 逐语审计实证（2026-11-27）：B03 末句「附件模板按官方原文下载」"
          "在 30+ 语向整句漏译；因该句是解读段最后一句，漏掉后块数、标记、"
          "P21-P27 全部对齐，旧机检 0 error。装配前人工逐语对读才发现。"
          "本条把「模板」+「官方/原文/下载」做成块级共现判据，专治整句消失。"
          "REG359 回流：sq 写本语 shablloni/formulari 被误报，原词表只有 "
          "szablon/șablon/šablon 邻语形，补 sq 词干 shabllon/formular。",
}

# 模板/样式的多语词形（含词干；只用于本锚块，不做全文术语判断）
_TEMPLATE = (
    "template", "templates", "model", "models", "modèle", "modèles",
    "modello", "modelli", "plantilla", "plantillas", "modelo", "modelos",
    "sjabloon", "sjablonen", "vorlage", "vorlagen", "mal", "maller",
    "mall", "mallit", "šablona", "šablony", "šablóna", "šablóny",
    "predloga", "predloge", "predložak", "predlošci", "предлошци",
    "шаблон", "шаблоны", "шаблони", "шаблона", "şablon", "şablonlar",
    "υπόδειγμα", "υποδείγματα", "様式", "添付", "서식", "부속", "模板",
    "模版", "قالب", "قوالب", "نموذج", "الگو", "مدل", "टेम्पलेट",
    "प्रारूप", "टेम्प्लेट", "নমুনা", "வார்ப்புரு", "ஆக்டம்",
    "టెంప్లేట్", "ಟೆಂಪ್ಲೇಟ್", "ടെംപ്ലേറ്റ്", "mẫu", "templat", "plantill", "sablon", "szablon", "șablon", "șabloa", "ձևանմուշ", "შაბლონ", "ढाँचा", "ආකෘත", "แบบฟอร์ม", "سانچ", "תבנית", "תבני",
    "fomu", "ఫారం", "ಫಾರಂ", "ഫോം", "форм", "blanket",
    # 站方 11-29 REG136/69 实测补充（模板/样式词本语屈折干）
    "verklaringsvorm", "nümunə", "ўзор", "узор", "образец", "vzor",
    "vzorec", "wzór", "muster", "minta", "ნიმუშ", "نمون", "नमूना",
    "mfano", "зразок", "obrazac", "mintáját", "образац",
    # REG69 实测屈折形
    "skabelon", "obrascu", "contoh", "wzoru", "образцу", "kiolezo",
    "மாதிரி", "зразком", "नमूने",
    # REG359 回流：sq 阿尔巴尼亚语「模板/表格」本语词形 shablloni/formulari。
    # 原表只有 szablon/șablon/šablon 等邻语形，sq 写 shablloni 被误报 R40，
    # 应急改 modeli 才过；补 sq 词干避免再用非本语词凑判据。
    "shabllon", "formular",
)

# 官方/原文/下载三类语义（任一在场即可；避免把「从官方原文取得」误判为漏译）
_SOURCE = (
    "download", "downloaded", "herunterlad", "télécharg", "descarg",
    "descarreg", "descarre", "scaric", "scaricat", "baix", "baixad",
    "carreg", "lastes", "lastet", "lasta", "ladda", "laddas", "laden",
    "gedownload", "pobierz", "pobran", "stiahn", "stiahol", "preuz",
    "prenes", "prenest", "изтегл", "свали", "скач", "загруз", "спамп",
    "бяруцца", "берутся", "беруться", "взять", "دریافت", "ڈاؤن لوڈ",
    "डाउनलोड", "ডাউনলোড", "බාග", "பதிவிற", "డౌన్లోడ్",
    "ಡೌನ್ಲೋಡ್", "ഡൗൺലോഡ്", "tải", "muat turun", "muat", "unduh",
    "diunduh", "ดาวน์โหลด", "indir", "yükle", "endir", "laai", "naloži",
    "official", "original", "officiel", "oficial", "ufficiale", "amtlich",
    "offiziell", "origineel", "officiële", "officiell", "virallinen",
    "alkuperäis", "amptelike", "oorspronklike", "официаль", "оригинал",
    "афіцый", "официал", "званичн", "uradni", "izvirn", "služben",
    "izvorn", "المعتمد", "الرسمي", "الأصل", "رسمی", "اصلی", "आधिकारिक",
    "मूल", "সরকারি", "মূল", "නිල", "මූල", "அதிகாரப்பூர்வ", "மூல",
    "అధికారిక", "మూల", "ಅಧಿಕೃತ", "ಮೂಲ", "ഔദ്യോഗിക", "അടിസ്ഥാന",
    "chính thức", "gốc", "resmi", "asal", "rasmi", "asili", "λαμβάν", "stáhn", "letölt", "shkarko", "ダウンロード", "다운로드", "רשמי", "ներբեռն", "გადმოწერ", "pobra", "descarc",
    "官方", "原文", "下载",
)


def _has_any(text, tokens):
    low = text.lower()
    return any(t in low for t in tokens)


def run(view, emit):
    for art in view.articles:
        zblocks = art.blocks("zh")
        if not zblocks:
            continue
        idx = None
        for i, b in enumerate(zblocks):
            if "附件" in b and "模板" in b:
                idx = i
                break
        if idx is None:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg)
            if idx >= len(blocks):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "附件模板段缺失：母版第 %d 块含「附件」+「模板」，译文只有 %d 块"
                     % (idx + 1, len(blocks)))
                continue
            blk = blocks[idx]
            # 站方 11-29 回流：母版锚块本身是否含「官方/原文/下载」语义。
            # REG136/REG69 的母版只说「附…模板两个附件」「按模板编制」，
            # 并无官方/下载语义；译语忠实译出 template/Muster 即已到位。
            # 只在母版含 _SOURCE 时才要求译语也含，避免射程过宽误伤。
            zh_need_source = _has_any(zblocks[idx], _SOURCE)
            if not _has_any(blk, _TEMPLATE) or (zh_need_source and not _has_any(blk, _SOURCE)):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "附件模板句疑似整句漏译/截断：母版第 %d 块为「%s…」，"
                     "译文同块缺少「模板」%s语义"
                     % (idx + 1, (zblocks[idx][:28] + "…") if len(zblocks[idx]) > 28
                        else zblocks[idx],
                        "或「官方/原文/下载」" if zh_need_source else ""))


