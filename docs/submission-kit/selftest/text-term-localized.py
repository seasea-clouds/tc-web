# -*- coding: utf-8 -*-
"""自检：P31 —— 拉丁语向术语未本地化 + Unicode 词边界"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # nl 用英文 bonded warehouse，本语应有词形（策略库 term-localization 词表）
    p = H.lang_file(work, "nl")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nWij controleren het bonded warehouse elke week.\n")


def unicode_boundary():
    p = Path(__file__).resolve().parents[1] / "plugins" / "text-term-localized.py"
    spec = importlib.util.spec_from_file_location("p31draft", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    table = {"import": {"es": "importación"}}
    bad = mod._term_hits(table, "es",
                         "La mercancía sigue importándose sin control.")
    assert bad == [], bad
    good = mod._term_hits(table, "es", "import de mercancías sin control.")
    assert good == [("import", "importación")], good
    accent = mod._term_hits(table, "es", "La importación sigue sin control.")
    assert accent == [], accent


def variants():
    """同语向多变体（target 格 | 并列）：含英文原词形即自反跳过；命中时
    报错只显示首选形，不打印 | 拼接串。"""
    p = Path(__file__).resolve().parents[1] / "plugins" / "text-term-localized.py"
    spec = importlib.util.spec_from_file_location("p31draft2", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # 自反：hr 登记 yuan|juan，正文写 yuan 属合规，不红
    reflex = mod._term_hits({"yuan": {"hr": "yuan|juan"}}, "hr",
                            "novčana kazna do 10 000 yuan.")
    assert reflex == [], reflex
    # 非自反：nl 两个本语变体，正文照抄英文 bonded → 命中，首选形在前
    multi = mod._term_hits(
        {"bonded": {"nl": "bondedopslag|bondenlager"}},
        "nl", "bonded warehouse")
    assert multi == [("bonded", "bondedopslag")], multi


def official_literal_exempt():
    """官方英文串豁免（REG362 回流）：登记在 official-en-literal 的系统名不报
    「术语未本地化」，同一正文里独立的英文词仍报——豁免只覆盖字面串本身。"""
    import re
    p = Path(__file__).resolve().parents[1] / "plugins" / "text-term-localized.py"
    spec = importlib.util.spec_from_file_location("p31draft3", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 4c 去全局：_term_hits 改收 official 参数，测试正则显式传入，
    # 不再换出/换回模块级 _OFFICIAL_RX（该全局已删）。
    official = re.compile(r"Golden\s+Customs|Gold\s+Customs", re.I)
    table = {"customs": {"nl": "douane"}, "import": {"de": "Einfuhr"}}
    kept = mod._term_hits(table, "nl",
                          "Wij gebruiken Golden Customs II als systeem.",
                          official)
    assert kept == [], kept
    control = mod._term_hits(table, "nl",
                             "De customs controleert de zending.", official)
    assert control == [("customs", "douane")], control
    # 豁免字面串不掩盖同句里的其他英文词
    mixed = mod._term_hits({"import": {"de": "Einfuhr"}},
                           "de", "Im Golden Customs II gilt Import.",
                           official)
    assert mixed == [("import", "Einfuhr")], mixed


def url_mask_exempt():
    """URL/FQDN/邮箱掩码（REG419 回流）：官方网址域名里的英文词不是
    「术语未本地化」；同句正文里的裸词照报，掩码只覆盖网址本身。"""
    p = Path(__file__).resolve().parents[1] / "plugins" / "text-term-localized.py"
    spec = importlib.util.spec_from_file_location("p31draft4", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    table = {"customs": {"nl": "douane"}, "bonded": {"nl": "bondedopslag"}}
    # 官方网址域名：不报
    url = mod._term_hits(table, "nl",
                         "Zie https://online.customs.gov.cn voor details.")
    assert url == [], url
    fqdn = mod._term_hits(table, "nl", "Bezoek online.customs.gov.cn.nu.")
    assert fqdn == [], fqdn
    email = mod._term_hits(table, "nl", "Mail naar info@customs.gov.cn.")
    assert email == [], email
    # 正文裸词：照报
    bare = mod._term_hits(table, "nl", "De customs controleert de zending.")
    assert bare == [("customs", "douane")], bare
    # 混排：网址豁免不掩盖同句裸词
    mixed = mod._term_hits(table, "nl",
                           "De customs en https://online.customs.gov.cn zijn anders.")
    assert mixed == [("customs", "douane")], mixed
    # 其他术词在网址外仍报（掩码不误伤 bonded/import）
    other = mod._term_hits(table, "nl", "Het bonded warehouse is gesloten.")
    assert other == [("bonded", "bondedopslag")], other


if __name__ == "__main__":
    rc = H.main([("P31", mutate, "nl 使用英文 bonded")])
    if rc:
        raise SystemExit(rc)
    unicode_boundary()
    print("P31 unicode boundary OK")
    variants()
    print("P31 variants OK")
    official_literal_exempt()
    print("P31 official literal OK")
    url_mask_exempt()
    print("P31 url mask OK")
    raise SystemExit(0)
