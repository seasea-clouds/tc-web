# -*- coding: utf-8 -*-
"""自检：P37 —— 罚款金额缺币种词（裸金额）报红；带币种 / 非罚款数字 /
列举项 / original 标记块 / 外币误用均不放成红；REG297 存量零假红实测。

臂分两层：
  ① 纯函数直测：注入裸金额 → 必红；带币种、条号日期、列举项、标记块、
     外币、未登记语向、块数不一致 → 不红；
  ② 存量扫描：读 REG297 48 语正文，按母版锚定块逐语对齐，必须零 finding
     （本篇八语裸金额已修；词表补齐后不应有假红）。篇不存在时跳过该层并注明。
"""
import argparse
import importlib.util
import sqlite3
import sys
from pathlib import Path

_here = Path(__file__).resolve()
__ROOT = None
for _p in _here.parents:
    if (_p / "submission-kit" / "plugins").is_dir():
        __ROOT = _p
        break
if __ROOT is None:
    raise SystemExit("找不到 submission-kit/plugins 根目录")
KIT = __ROOT / "submission-kit"
_DRAFT = _here.parent.parent / "plugin" / "numbers-fine-currency-missing.py"
PLUGIN = _DRAFT if _DRAFT.exists() else (
    KIT / "plugins" / "numbers-fine-currency-missing.py")
sys.path.insert(0, str(KIT))


def _load():
    sp = importlib.util.spec_from_file_location("p37_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _db_maps():
    """从 glossary.db 取 yuan 人民币词形表与 forbidden-currency 外币表。"""
    db = sqlite3.connect(str(KIT / "data" / "glossary.db"))
    yuan = {}
    for v, t in db.execute(
            "select value,target from lexicons where id='term-localization' "
            "and key='yuan'"):
        yuan.setdefault(v, []).append(t)
    foreign = {}
    for k, v in db.execute(
            "select key,value from lexicons where id='forbidden-currency'"):
        foreign.setdefault(k, []).append(v)
    db.close()
    return yuan, foreign


M_FINE = "食品进口商在备案中提供虚假备案信息的，海关处1万元以下罚款。"
M_DATE = ("本办法自2022年1月1日起施行。2011年9月13日原国家质量监督检验"
          "检疫总局令第144号公布。")
M_LIST = "（三）出口未获得备案出口食品生产企业生产的食品的；"
M_MARKER = "<!-- original -->"

# 本次回流的八语裸金额实证（已修；注入样本按修前形状构造）
BARE = {
    "be": "мытня накладае штраф у памеры да 10 000.",
    "cs": "Pokud dovozce předložil falešné údaje, celní úřad uloží pokutu do 10 000.",
    "ko": "수입업자가 허위 자료를 제출한 경우 세관은 10,000 이하 과태료를 부과한다.",
    "pl": "urz celny nakłada grzywnę w wysokości do 10 000.",
    "ro": "autoritatea vamală aplică o amendă de până la 10 000.",
    "ru": "tamozhnja nalagaet shtraf do 10 000.",
    "sk": "uloží colný úrad pokutu do výšky 10 000.",
    "uk": "mytnicyja nakładaє shtraf do 10 000.",
}
TEST_YUAN = {
    "be": ["юан"], "cs": ["juan"], "ko": ["위안"], "pl": ["juan"],
    "ro": ["iuan"], "ru": ["юан"], "sk": ["juan"], "uk": ["юан"],
}

# REG346 / REG297 回流的人民币屈折与拼写变体反例：全部必须不红。
# 词形真源在 glossary（term-localization/yuan 同语向多变体行），词干后短
# 屈折后缀由判据容忍；本条不内置硬编码人民币词表。
INFLECT_NEG = {
    "hr": "carina izriče novčanu kaznu do 10 000 juana.",
    "pl": "urz celny nakłada grzywnę do 10 000 yuanów.",
    "ro": "amendă de până la 10 000 de iuan.",
    "ro-yuani": "amendă de până la 10 000 yuani.",
    "sl": "carina izreče globo do 10 000 juanov.",
    "ca": "multa de fins a 10.000 iuan.",
    "sr": "kazna do 10 000 јуана.",
}
INFLECT_LANG = {
    "hr": "hr", "pl": "pl", "ro": "ro", "ro-yuani": "ro",
    "sl": "sl", "ca": "ca", "sr": "sr",
}


def _run(m, yuan, foreign, lang, tblocks, mblocks=(M_FINE,)):
    return m.evaluate(list(mblocks), list(tblocks), yuan, foreign, lang,
                      "test-slug")


def direct(m, yuan, foreign):
    ok = True

    # ① 八语裸金额 → 必红
    for lang, text in BARE.items():
        got = _run(m, TEST_YUAN, foreign, lang, [text])
        want = 1
        good = len(got) == want
        ok &= good
        print("  %-4s 裸金额 %-3s 命中=%d（期望 %d）"
              % ("OK" if good else "FAIL", lang, len(got), want))

    # ② 带币种 → 不红（ru юаней 屈折形子串命中 юан）
    cur = _run(m, TEST_YUAN, foreign, "ru",
               ["tamozhnja nalagaet shtraf do 10 000 юаней."])
    good = not cur
    ok &= good
    print("  %-4s 带币种 юаней 不红：%s" % ("OK" if good else "FAIL", cur))

    # ③ 非罚款数字（条号/日期/文号）→ 锚定失败，不红
    nonfine = _run(m, TEST_YUAN, foreign, "ru",
                   ["2022-01-01"], mblocks=[M_DATE])
    good = not nonfine
    ok &= good
    print("  %-4s 日期/文号块不红：%s" % ("OK" if good else "FAIL", nonfine))

    # ④ 纯数字列举项（第七十二条）→ 不红
    listing = _run(m, TEST_YUAN, foreign, "ru",
                   ["(3) food produced by a non-filed producer."],
                   mblocks=[M_LIST])
    good = not listing
    ok &= good
    print("  %-4s 第七十二条列举项不红：%s" % ("OK" if good else "FAIL", listing))

    # ⑤ original 标记块 → 不红
    marker = _run(m, TEST_YUAN, foreign, "ru", [M_MARKER])
    good = not marker
    ok &= good
    print("  %-4s original 标记块不红：%s" % ("OK" if good else "FAIL", marker))

    # ⑥ 外币邻近数字 → 归 P32，本条不重复报
    foreign_text = _run(m, TEST_YUAN, foreign, "ro",
                        ["o amendă de 500 euro."])
    good = not foreign_text
    ok &= good
    print("  %-4s 外币 euro 不重复报：%s"
          % ("OK" if good else "FAIL", foreign_text))

    # ⑦ 未登记语向（yuan 表缺形）→ 跳过，不红
    unreg = _run(m, TEST_YUAN, foreign, "zz", ["fine up to 10 000."])
    good = not unreg
    ok &= good
    print("  %-4s 未登记语向跳过：%s" % ("OK" if good else "FAIL", unreg))

    # ⑧ 块数不一致 → 跳过对齐，不红
    mismatch = _run(m, TEST_YUAN, foreign, "ru",
                     ["only one translated block"],
                     mblocks=[M_FINE, M_LIST])
    good = not mismatch
    ok &= good
    print("  %-4s 块数不一致跳过：%s" % ("OK" if good else "FAIL", mismatch))

    # ⑨ 屈折 / 拼写变体（glossary 登记形）→ 不红；接 DB 词表分组
    for tag, text in INFLECT_NEG.items():
        lg = INFLECT_LANG[tag]
        cur = _run(m, yuan, foreign, lg, [text])
        good = not cur
        ok &= good
        print("  %-4s 屈折变体 %-9s 不红：%s"
              % ("OK" if good else "FAIL", tag, cur))

    return ok


def corpus_scan(m, yuan, foreign):
    """REG297 存量零假红实测；篇不在工作区时跳过并注明。"""
    root = (__ROOT / "submission" / "regulations" /
            "REG297-gacc-decree-249-import-export-food-safety-management" /
            "work" / "regulation" /
            "gacc-decree-249-import-export-food-safety-management" /
            "content")
    if not root.exists():
        print("  SKIP REG297 篇不在工作区，存量零假红层跳过")
        return True
    import re
    slug = "gacc-decree-249-import-export-food-safety-management"

    def read(lg):
        p = root / lg / (slug + ".mdx")
        if not p.exists():
            return None
        txt = p.read_text(encoding="utf-8")
        mm = re.match(r"\A---\r?\n.*?\r?\n---[ \t]*\r?\n+", txt, re.S)
        return txt[mm.end():] if mm else txt

    def blocks(body):
        return [b.strip() for b in (body or "").split("\n\n") if b.strip()]

    zh = blocks(read("zh"))
    findings, scanned = [], 0
    langs = sorted(d.name for d in root.iterdir() if d.is_dir())
    for lg in langs:
        body = read(lg)
        if body is None or lg == "zh":
            continue
        scanned += 1
        for sev, where, detail in evaluate_safe(
                m, zh, blocks(body), yuan, foreign, lg, slug):
            findings.append((lg, detail))
    print("  存量扫描：%d 语 / zh %d 块，finding=%d"
          % (scanned, len(zh), len(findings)))
    for lg, detail in findings[:20]:
        print("    %s %s" % (lg, detail))
    return not findings


def evaluate_safe(m, zb, tb, yuan, foreign, lg, slug):
    return m.evaluate(zb, tb, yuan, foreign, lg, slug)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tmp", default="")
    ap.parse_args()
    m = _load()
    yuan, foreign = _db_maps()
    ok = direct(m, yuan, foreign)
    ok &= corpus_scan(m, yuan, foreign)
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
