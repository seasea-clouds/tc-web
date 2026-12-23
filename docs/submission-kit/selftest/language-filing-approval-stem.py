# -*- coding: utf-8 -*-
"""自检：R54 v6（REG355/REG371/REG388）——句级对齐 + 多语备查词形 + 定位失败 info。

同时保留 v2/v3/v4 全部断言（备案块批准词、id 子串、REG392 批准锚计数）。
"""
import importlib.util
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_NAME = "language-filing-approval-stem.py"
_CANDIDATES = []
# 草稿布局：selftest/ 与 plugin/ 平级；若本文件就在 plugin/ 目录则同目录。
if os.path.basename(_HERE) == "plugin":
    _CANDIDATES.append(os.path.join(_HERE, _NAME))
_CANDIDATES.append(os.path.join(_HERE, "..", "plugin", _NAME))
# 安装布局：submission-kit/selftest/<name> → submission-kit/plugins/<name>
_p = _HERE
for _ in range(8):
    _p = os.path.dirname(_p)
    _CANDIDATES.append(os.path.join(_p, "submission-kit", "plugins", _NAME))
_PLUG = next((c for c in _CANDIDATES
              if os.path.exists(c) and os.path.abspath(c) != os.path.abspath(__file__)),
             None)
if _PLUG is None:
    raise SystemExit("找不到插件草稿：%s" % _NAME)

_s = importlib.util.spec_from_file_location("r54_v6", _PLUG)
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)

# (lang, master_block, target_block, 期望)
# expect: "none"=无任何 finding；"warn"=至少一条 warning；"info"=至少一条 info 且无 warning
CASES = [
    # ---- v2：备案块内许可/批准词，备案义由本语登记词承载 ----
    ("bn", "核验食品生产经营许可、仅销售预包装食品备案及直播人员身份",
     "খাদ্য উৎপাদন ও বিক্রয় অনুমোদন, শুধুমাত্র পূর্বপ্যাকেজড খাদ্য বিক্রয়ের নিবন্ধন", "none"),
    ("he", "核验食品生产经营许可、仅销售预包装食品备案",
     "רישיון לייצור ולמכירת מזון, רישום למכירת מזון ארוז מראש בלבד", "none"),
    ("sk", "核验食品生产经营许可、仅销售预包装食品备案",
     "povolenia na výrobu, oznámenie o predaji výlučne balených potravín", "none"),
    ("sr", "核验食品生产经营许可、仅销售预包装食品备案",
     "дозволе за производњу, пријаву само продаје претходно паковане хране", "none"),
    ("uk", "核验食品生产经营许可、仅销售预包装食品备案",
     "дозволи на виробництво, реєстрацію продажу лише фасованих харчів", "none"),
    # ---- v3：id administratif 子串不得误命中 ratif ----
    ("id", "检疫锚地由港务监督机关和卫生检疫机关共同确定，报交通、卫生行政部门备案",
     "ditapkan bersama dan dilaporkan kepada departemen administratif kesehatan untuk dicatat", "none"),
    # ---- v4：母版同句「经国务院批准……备案」，译文批准词形数不超锚数 ----
    ("ru", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Учреждения, учрежденные по организации Китайской международной торговой "
     "палаты с утверждения Государственного совета, ставятся на учет в органе юстиции.", "none"),
    ("be", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Установы, заснаваныя па арганізацыі Кітайскай міжнароднай гандлёвай палаты "
     "з зацвярджэння Дзяржаўнага савета, ставяцца на ўлік у органе юстыцыі.", "none"),
    ("bg", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Институциите, създаени по организацията на Китайската международна търговска "
     "палата с утвърждаване на Държавния съвет, се вписват отчетно в правосъдния орган.", "none"),
    ("hu", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Az Államtanács jóváhagyásával létrehozott intézményt az Államtanács "
     "igazságügyi közigazgatási szervénél kell nyilvántartásba bejegyeztetni.", "none"),
    ("pl", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Instytucja zorganizowana przez Chińską Izbę Handlu Międzynarodowego za zgodą "
     "Rady Państwa podlega zgłoszeniu do departamentu administracji sądowej.", "none"),
    ("bn", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "রাজ্য পরিষদের অনুমোদনক্রমে চীনের আন্তর্জাতিক চেম্বার অব কমার্স কর্তৃক গঠিত "
     "প্রতিষ্ঠান রাজ্য পরিষদের বিভাগে রেকর্ড জমা দেবে।", "none"),

    # ---- v5 REG355 b40：hr/sl 单句，批准+登记词同句，登记词形补全 ----
    ("hr", "2．在贸易开始前，出口国官方应向中方提供植物检疫证书样本，以便确认和备案。",
     "(2)Prije početka trgovine tijelo zemlje izvoznice dostavlja kineskoj strani uzorak "
     "fitosanitarnog certifikata radi potvrde i evidentiranja.", "none"),
    ("sl", "2．在贸易开始前，出口国官方应向中方提供植物检疫证书样本，以便确认和备案。",
     "(2) Pred začetkom trgovanja organ države izvoznice posreduje kitajski strani vzorec "
     "fitosanitarnega spričevala za potrditev in prijavo.", "none"),

    # ---- v5 REG371 b1：母版按分号两小句，备案在第1句，批准在第2句（跨句合法共存）----
    ("en", "本规定明确申报义务：收发货人可自行申报，也可委托报关企业申报，申报前须依法备案；"
           "以电子数据报关单方式为主，经海关同意可用纸质报关单，两者效力同等。",
     "These Provisions define declaration duties: the consignor may declare itself or entrust "
     "a broker, and must file with customs in advance; electronic forms are the main method, "
     "paper forms being allowed on approval with equal effect.", "none"),
    ("hr", "本规定明确申报义务：收发货人可自行申报，也可委托报关企业申报，申报前须依法备案；"
           "以电子数据报关单方式为主，经海关同意可用纸质报关单，两者效力同等。",
     "Ova Pravila utvrđuju obveze prijave: deklaracija se podnosi samostalno ili preko "
     "zastupnika, uz prethodni upis u registar kod carine; glavni je način elektronička "
     "deklaracija, papirnata se dopušta uz odobrenje carine.", "none"),
    ("pt", "本规定明确申报义务：收发货人可自行申报，也可委托报关企业申报，申报前须依法备案；"
           "以电子数据报关单方式为主，经海关同意可用纸质报关单，两者效力同等。",
     "O regulamento fixa os deveres de declaração: a declaração faz-se diretamente ou através "
     "de despachante, após o registo; o meio eletrónico é prevalente, o papel depende de "
     "autorização.", "none"),

    # ---- v5 同句既有 file 又有 approval：合法并列，不报 ----
    ("en", "企业应在申报前向海关备案，经海关批准后办理后续手续。",
     "The enterprise shall file with customs before declaration and handle follow-up "
     "procedures after customs approval.", "none"),

    # ---- v5 块内无备案语义：即使有批准词也不报 ----
    ("en", "出口国官方应向中方提供植物检疫证书样本，以便确认。",
     "The exporting authority shall provide the Chinese side with a specimen for confirmation "
     "and approval.", "none"),

    # ---- 反例 A：对应备案句只有批准词、无任何登记词 → warning ----
    ("en", "企业应在申报前向海关备案。",
     "The enterprise shall obtain customs approval before declaration.", "warn"),
    ("hr", "企业应在申报前向海关备案。",
     "Poduzeće mora dobiti odobrenje carine prije podnošenja deklaracije.", "warn"),
    ("pt", "企业应在申报前向海关备案。",
     "A empresa deve obter autorização da alfândega antes da declaração.", "warn"),
    ("sl", "企业应在申报前向海关备案。",
     "Podjetje mora pred deklaracijo pridobiti odobritev carine.", "warn"),

    # ---- 反例 B：母版同句一个批准锚，译文批准词溢出（两处）且无登记词 → warning ----
    ("ru", "经国务院批准由中国国际商会组织设立的仲裁机构向国务院司法行政部门备案。",
     "Учреждения с утверждения Государственного совета направляются на утверждение "
     "в орган юстиции Государственного совета.", "warn"),

    # ---- v5 定位失败：母版单句、译文三句且无共享锚、整块批准无登记 → info（非 warning）----
    ("en", "出口国官方应向中方提供证书样本以便确认和备案。",
     "First sentence about trade. Second sentence gives approval. Third sentence ends here.",
     "info"),

    # ---- v6 REG388 b39：ro înregistrarea 的 registr 被 în- 前缀挡住 ----
    ("ro", "核验食品相关许可或者备案、食品合格证明文件等信息，并保存相关记录备查。",
     "să verifice autorizația sau înregistrarea alimentelor și documentele de certificare, "
     "și să păstreze înregistrările aferente pentru verificare.", "none"),
    # 反例：同语同句只有批准词、无备案登记词 → warning
    ("ro", "核验食品相关许可或者备案、食品合格证明文件等信息，并保存相关记录备查。",
     "să verifice autorizația alimentelor și documentele de certificare.", "warn"),

    # ---- v7 REG428：he 备案义由 לרישום（前缀 ל + רישום）承载，旧左边界假红 ----
    ("he", "相关指定认证机构应当向国家认监委备案后方可颁发认证证书。",
     "על גופי האישור המיועדים להגיש לרישום אצל המינהל הלאומי לפני מתן אישור.", "none"),

    # ---- REG430 回流：es/ro/sq 备案正形 inscrib/notific/paraqit + 同句授权机构 autoriz ----
    ("es", "生产者应当向授权机构备案能效标识。",
     "Los productores deben inscribir sus etiquetas ante el organismo autorizado.", "none"),
    ("ro", "生产者应当向授权机构备案能效标识。",
     "Producătorii trebuie să facă notificarea etichetei la organismul autorizat.", "none"),
    ("sq", "生产者应当向授权机构备案能效标识。",
     "Prodhuesit duhet të paraqesin etiketat pranë organit të autorizuar.", "none"),
]

# 旧 NEG_A：只有批准词、无备查词（母版无批准锚）→ warning
NEG_A = [
    ("bn", "核验食品生产经营许可、仅销售预包装食品备案", "খাদ্য অনুমোদন only"),
    ("he", "核验食品生产经营许可、仅销售预包装食品备案", "רישיון בלבד אישור"),
    ("sk", "核验食品生产经营许可、仅销售预包装食品备案", "povolenie a potvrdenie"),
    ("sr", "核验食品生产经营许可、仅销售预包装食品备案", "дозвола и одобрење"),
    ("uk", "核验食品生产经营许可、仅销售预包装食品备案", "дозвіл і затвердження"),
]


def _sev(got):
    return {s for _, _, s in got}


def main():
    ok = True
    n = 0
    for lg, mb, tb, expect in CASES:
        n += 1
        got = M.evaluate([mb], [tb])
        sevs = _sev(got)
        if expect == "none":
            good = not got
        elif expect == "warn":
            good = "warning" in sevs and "info" not in sevs
        elif expect == "info":
            good = "info" in sevs and "warning" not in sevs
        else:
            good = False
        print("  %-4s [%-4s] %s %s" %
              (lg, expect, "OK" if good else "FAIL",
               "" if good else "-> %r" % (got,)))
        ok &= good

    for lg, mb, tb in NEG_A:
        n += 1
        got = M.evaluate([mb], [tb])
        good = "warning" in _sev(got)
        print("  A/%-3s [warn ] %s %s" %
              (lg, "OK" if good else "FAIL", "" if good else got))
        ok &= good

    if not ok:
        raise SystemExit("R54 v6 断言未全过")
    print("R54 v6 断言 %d/%d PASS" % (n, n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
