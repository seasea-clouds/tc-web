# -*- coding: utf-8 -*-
"""自检：P169 —— 非拉丁脚本正文拉丁字母混入（词内嵌 / 整词未译）。
注入臂：el 正文追加「ηλεκτρικάproduk」→ 必须报；还原 → 归零。
单元臂：直调 run()，断言额尔金式合法内容（GB/T 26572-2011、RoHS、SAMR）不报、
拉丁稿（sr 拉丁写法）整语跳过、zh 不判、URL 与 markdown 链接不被算作未译词。"""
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

NAME = "language-latin-intrusion.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "el", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nΤα ηλεκτρικάproduk της αγοράς πρέπει να συμμορφώνονται.\n")


def _load():
    sp = importlib.util.spec_from_file_location("p169_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()
    # 草稿臂从 tmp/ 加载时，插件内 latin-allow 的兜底读库路径会指向草稿目录；
    # 指回工具包内路径，让「学名种加词在放行集」这条断言读到真实 glossary.db。
    try:
        _kit_plugin = (_KIT / "plugins" / NAME) if _KIT else None
        if _kit_plugin and _kit_plugin.exists():
            m.__file__ = str(_kit_plugin)
    except Exception:                                    # noqa: BLE001
        pass

    class _Art:
        slug = "unit-p169"
        langs = ("el", "ne", "sr", "zh", "ur")
        # F-06 回流：母版正文里被引用的外语原词（西班牙语包装词 polen）
        master_body = "蜂花粉包装上原本印的是西班牙语的 polen，中文标签重做。"

        @staticmethod
        def blocks(lg):
            if lg == "ur":
                # 合法：RGSEAA 西班牙语官方名 + 阿语逗号(،)相邻，标点应视为分隔符，不报族A
                return ["سب کچھ RGSEAA (Registro General Sanitario de Empresas Alimentarias y Alimentos، ہسپانیے کا عمومی رجسٹری ہے) کے تحت ہوگا اور ادارہ اسے لاگو کرے گا۔",
                        "یہ دستاویز عوامی مفاد کے لیے ہے اور سرکاری سطح پر منظور شدہ ہے۔"]
            if lg == "el":
                return [
                    "Το πρότυπο GB/T 26572-2011 και το RoHS ισχύουν από την 1η Αυγούστου 2027.",
                    "Οι επιχειρήσεις SAMR και MIIT εφαρμόζουν τις μεθόδους δοκιμής.",
                    "Τα ηλεκτρικάproduk της αγοράς πρέπει να συμμορφώνονται.",
                    "Η συσκευασία έφερε τυπωμένο το πολεν polen, όπως και στο πρωτότυπο.",
                    "Βλ. [οδηγό](/el/packages/) και https://example.com/doc για λεπτομέρειες.",
                ]
            if lg == "ne":
                return ["परीक्षण विधihरू GB/T 39560 अनुसार लागू गरिन्छन् भने सम्बन्धit भाग पनि।"]
            if lg == "sr":
                return ["Proizvodi koji se prodaju podležu proceni usklađenosti sa standardom.",
                        "Ovaj dokument je primer latinice i ne treba ga proveravati."]
            return ["常常有人问，这一项到底怎么办，RoHS 与 GB 标准均适用。"]

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(), emit)
    locs = [l for l, _, _ in out]
    if not any(l.startswith("el/") for l in locs):
        raise SystemExit("P169 单元臂：el 词内嵌拉丁未报")
    if not any(l.startswith("ne/") for l in locs):
        raise SystemExit("P169 单元臂：ne 词内嵌拉丁未报")
    if any(l.startswith("zh/") for l in locs):
        raise SystemExit("P169 单元臂：zh 不应判")
    if any(l.startswith("sr/") for l in locs):
        raise SystemExit("P169 单元臂：拉丁稿 sr 应整语跳过")
    el_all = [msg for l, _, msg in out if l.startswith("el/")]
    if el_all and "polen" in el_all[0]:
        raise SystemExit("P169 单元臂：母版引用的外语原词 polen 应放行（F-06 回流）")
    if any(l.startswith("ur/") and "本地脚本词内嵌" in msg for l, _, msg in out):
        raise SystemExit("P169 单元臂：ur 拉丁官方名+阿语逗号(،)应放行（RTL标点视为分隔，非本地字母）")
    el_msg = [msg for l, _, msg in out if l.startswith("el/")][0]
    for bad in ("GB/T", "RoHS", "SAMR", "MIIT", "example", "packages", "doc"):
        if bad in el_msg:
            raise SystemExit("P169 单元臂：合法内容 %s 不应命中：%s" % (bad, el_msg))
    # 学名种加词由 latin-allow 词表放行（REG439 回流）：不靠把词写进代码。
    # 2026-12-23 写入口收窄：插件不再直读库，假 view 下放行集只有内置兜底
    # （学名不在——预期行为）。单元臂改从真库经 `_lexicon` 正规通道装载
    # latin-allow（与 submit.py 运行时同一数据面），再断言扫描行为。
    import sqlite3
    _db = _KIT / "data" / "glossary.db"
    _vals = [r[0] for r in sqlite3.connect(str(_db)).execute(
        "select value from lexicons where id='latin-allow'")]
    class _Ctx:
        lexicons = {"latin-allow": [{"value": v} for v in _vals]}
    class _LexView:
        ctx = _Ctx()
    m._ALLOW_CACHE.clear()     # 主流程已用假 view 缓存过空集；清掉再按真词表装载
    allow = m._allow_words(_LexView())
    if "monocytogenes" not in allow:
        raise SystemExit("P169 单元臂：latin-allow 未装载（学名种加词应在放行集）")
    gr = m._RANGES["greek"]
    sci = "Η Listeria monocytogenes ελέγχεται σε δείγματα τροφίμων."
    hits = m._scan("el", sci, gr, allow)
    if [h for h in hits if "monocytogenes" in h[1] or "listeria" in h[1].lower()]:
        raise SystemExit("P169 单元臂：合法学名 Listeria monocytogenes 被判未译：%s" % hits)
    # 反证：同一形状的普通小写词（未入词表）仍要报
    if not [h for h in m._scan("el", "Το προϊόν produk ελέγχεται.", gr, allow)]:
        raise SystemExit("P169 单元臂：未入词表的小写词应仍报")
    sev = [s for l, s, _ in out if l.startswith("el/")][0]
    if sev != "error":
        raise SystemExit("P169 单元臂：词内嵌拉丁应为 error，实得 %s" % sev)
    print("  报点样例：%s" % el_msg[:150])
    print("P169 单元臂 PASS（词内嵌命中 error + 白名单/链接放行 + 拉丁稿跳过 + zh 排除）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P169", mutate, "el 正文词内嵌拉丁字母", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
