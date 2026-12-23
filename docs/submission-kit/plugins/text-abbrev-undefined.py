# -*- coding: utf-8 -*-
"""P147：缩写首现未界定——全大写字母缩写用了 ≥3 次却从未在正文给出全称

REG396（《中医药传统知识保护条例》，国务院令第 850 号，2026-12-08）主线程
逐语终审实证：be 全篇 25 处 `ТКМ`、af 全篇 37 处 `TCM`，首现处（be 第四条、
af 第四条）直接以缩写作主语，全篇没有任何一处写成「全称（缩写）」——读者
无法从译文本体裁出 ТКМ / TCM 指的是「传统中医药」。机检全绿：既有判据里
只有 `text-acronym-paren-space`（括注与缩写之间的空格）、`language-sci-name-abbrev`
（拉丁学名缩写），**没有任何一条要求缩写在首现处被界定**，于是「先斩后奏
式缩写」是盲区。

口径：
  * 射程：regulation body，zh 与 CJK 语向不判；
  * 候选：2–6 个字母的全大写词（拉丁 / 西里尔），排除罗马数字；
  * 阈值：同篇出现 ≥3 次（偶发一次的大写词多为专名，不判）；
  * 界定：任一出现处被括注包裹（`（…ТКМ）` 或 `(TCM)`），或首现处前后
    80 字符内出现本语「简称/缩写/以下简称」类标记词，视为已界定；
  * 未界定则报 warning，逐篇逐缩写一条，附出现次数与首现块号。
定级 warning：缩写是否可接受最终由人工裁定（如国际通行缩写），判据只负责
把「未界定的缩写」摆到审核面前，不阻断交付。
"""
import re

RULE = "P147"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-08 REG396 逐语终审回流：be `ТКМ`（25 次）、af `TCM`（37 次）"
          "全篇未界定，首现即以缩写指代「传统中医药」，而机检 0 error——"
          "既有判据只管括注空格与拉丁学名缩写，不管「缩写首现是否给出全称」。"
          "本条按「全大写 2–6 字母、同篇 ≥3 次、无括注/无简称标记」三条件命中，"
          "只报 warning 供终审裁定。"
          "v2（同篇回流）：af 已在第四条写成「TCM-departement（die departement"
          " vir tradisionele Chinese geneeskunde）」，缩写后紧跟括注释义属已界定，"
          "v1 只认「缩写被括注包裹」，把这种括注在后的合法形也判红；v2 增判"
          "「首现后 40 字符内紧跟括注」。"
          "v3（REG427 回流，2026-12-13）：标准编号前缀（GB、GB/T、ISO 9001 等）不是需要"
          "界定的缩写，旧式对「GB」全篇 20–21 次、无括注判 warning，本稿 34 语各一条噪声；"
          "现按「登记前缀集 + 紧邻数字」跳过，真未界定缩写（TCM/ТКМ 类）射程不变。"
          "v4（2026-12-21 维护者线，FEEDBACK L385）：国际通用缩写（QR/PDF/VAT/HS/GACC/ID）"
          "读者可还原全称，首现未括注报 warning 属过度——全库 12000 正文文件实测命中 "
          "GACC 92/HS 9/QR 7/VAT 2 条。这批降 info 供终审参考，机构缩写（NMPA/CNCA/"
          "CNIPA 等）与真未界定缩写（TCM/ТКМ 类）仍保持 warning，判定射程不变。",
}

_MIN_COUNT = 3
_WINDOW = 80
_ROMAN = re.compile(r"^[IVXLC]{1,4}$")
# v3（REG427 回流）：标准编号前缀不是需要界定的缩写（GB 在 «GB/T 26572-2011»、
# «GB 26572-2025» 里出现 20+ 次，47 语各报一条噪声）
_DESIG = frozenset(("GB", "GBZ", "GBT", "ISO", "IEC", "EN", "ASTM", "JIS",
                    "DIN", "ANSI", "BS", "SN"))
_DESIG_TAIL = re.compile(r"\s*[/]?\s*[A-Z]{0,2}\s*\d")
# v4（FEEDBACK L385）：国际通用缩写，读者可还原全称，未界定只报 info 不报 warning。
# 机构缩写（NMPA/CNCA/CNIPA/NVC/CMDE…）不在此集，仍按 warning 供终审裁定。
_COMMON = frozenset(("QR", "PDF", "VAT", "HS", "GACC", "ID"))

_CJK = set("zh ja ko")
_ACRO = re.compile(
    u"(?<![\\w])([A-ZА-ЯЁЎҐІЇЄ]{2,6})(?![\\w])")

_MARKERS = (
    "以下简称", "简称", "缩写", "以下称",
    "далей", "сокращ", "абрэвіятур", "абревіатур", "скороч",
    "në vijim", "viết tắt", "sau đây", "singkatan", "disingkat",
    "bundan sonra", "kısaltma", "sonra", "jäljempänä", "lyhenne",
    "forkortelse", "forkortning", "härefter", "nedan", "zwane dalej",
    "dalej", "zkratka", "skratka", "označ", "u daljnjem", "u nastavku",
    "u daljem", "skrajšan", "შემდგომში", "հապավում", "կրճատ",
    "اختصار", "إشارة", "संक्षेप", "संक्षिप्त", "সংক্ষেপ",
    "ตัวย่อ", "ต่อไปนี้", "이하", "以下", "略称",
)


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def _defined(blocks, tok):
    paren = re.compile(u"[（(][^)）]{0,90}" + re.escape(tok))
    for blk in blocks:
        if paren.search(blk):
            return True
    first = next((i for i, b in enumerate(blocks) if tok in b), None)
    if first is None:
        return True
    blk = blocks[first]
    pos = blk.find(tok)
    # v2：首现后 120 字符内紧跟括注释义（如「TCM-departement（…基因…）」）也算界定
    after = blk[pos:pos + 120]
    if re.search(r"[（(][^)）]{2,90}[)）]", after):
        return True
    head = blk[max(0, pos - _WINDOW):pos].casefold()
    return any(m.casefold() in head for m in _MARKERS)


def run(view, emit):
    for art in view.articles:
        for lang in art.langs:
            if lang in _CJK:
                continue
            blocks = _blocks(art.body(lang))
            text = "\n\n".join(blocks)
            seen = {}
            for i, blk in enumerate(blocks, 1):
                for m in _ACRO.finditer(blk):
                    tok = m.group(1)
                    if _ROMAN.match(tok):
                        continue
                    if tok in _DESIG or _DESIG_TAIL.match(blk[m.end():m.end() + 10]):
                        continue
                    seen.setdefault(tok, [0, i])
                    seen[tok][0] += 1
            for tok, (n, first_blk) in seen.items():
                if n < _MIN_COUNT:
                    continue
                if _defined(blocks, tok):
                    continue
                # v4：国际通用缩写降 info；机构缩写/真未界定缩写仍 warning。
                sev = "info" if tok in _COMMON else SEVERITY
                hint = ("（国际通用缩写，info 供参考）" if tok in _COMMON else "")
                emit(RULE, sev, "%s/%s" % (lang, art.slug),
                     "缩写「%s」全篇 %d 次、首现第 %d 块，未见任何「全称（缩写）」"
                     "或简称标记界定，请回读确认读者能否还原全称%s"
                     % (tok, n, first_blk, hint))
