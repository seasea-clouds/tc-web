# -*- coding: utf-8 -*-
"""自检：P36 —— 标识型数字逐块存活

四臂：
  1) insight：fr 把母版 1210 写成 1021（缺号 + 近形多出，error）；
  2) regulation：官方全文块母版无数字、fr 多插 244（v2.16 新增 warning 支）；
  3) regulation：母版中文金额「一千元以上一万元以下」，fr 漏写 10000
     （v2.x 金额面折叠后缺号仍报 error，确认增强未削弱防线）；
  4) regulation：母版年份 2006，fr 写成 2005 的本地化日期（v2.17 日期补位
     后错年仍报 error，确认增强未放行真错）。
另有 v2.17 行为断言：本地化日期连串不得误报缺号/多号，超长代码不得被当日期。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

ZH = "\n监管方式代码 1210 与 9610 分别对应保税电商与直购。\n"
FR = "\nLes codes 1021 et 9610 correspondent au commerce sous douane.\n"


def _append(work, lang, para):
    p = H.lang_file(work, lang)
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n" + para)


def _append_reg(work, lang, para):
    p = H.lang_file(work, lang, kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + para)


def mutate(work):
    # fr 把母版的 1210 写成 1021：块结构不变，只有一个编码错位
    _append(work, "zh", ZH)
    _append(work, "fr", FR)


def mutate_official_extra(work):
    # 官方全文块（marker 之后）：zh 两块——块A 无数字、块B 带 244（使母版全篇
    # known 含 244）；fr 块A 多插 244（该块母版没有）→ v2.16 必报 warning。
    # 块B 两侧同有 244，走原逻辑不报，确保臂只验证新增支。
    _append_reg(work, "zh", "本条规定按照有关要求执行。\n\n本公告编号 244。")
    _append_reg(work, "fr",
                "Le présent article s'applique selon l'annonce 244.\n\n"
                "L'annonce porte le numéro 244.")


def mutate_cn_money_missing(work):
    # REG301：母版中文金额数词折进 want；fr 漏写 10000 → 缺号 error 仍报。
    _append_reg(work, "zh", "第六十条 处一千元以上一万元以下罚款。")
    _append_reg(work, "fr", "Article 60. Une amende de 100 à 1000 yuan est infligée.")


def mutate_localized_date_wrong_year(work):
    # REG305：日期本地化只放行「年份真在场、格式不同」；把 2006 写成 2005
    # 时，即使 id_numbers 把日期吞成 01092005，仍须报缺 2006 的 error。
    _append_reg(work, "zh", "第二十七条 本条例自2006年9月1日起施行。")
    _append_reg(work, "fr", "Article 27. Le présent règlement entre en vigueur le 01.09.2005.")


def _assert_no_arabic_wan_fold():
    """REG302 回流：阿拉伯数字+万/亿+元 不应被金额正则误折出 10000。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        ("处5000元以上3万元以下罚款", set()),
        ("处1万元以上3万元以下罚款", set()),
        ("处一万元以上三万元以下罚款", {"10000", "30000"}),
        ("罚款二十万元", {"200000"}),
        # REG5 回流：母版「2万至20万元…交10万元」旧正则把孤立「万」折成
        # 10000，致 47 语译数 20000/200000/100000 全被误报缺 10000。
        ("货值不足 2 万元按全额，2 万至 20 万元按 50% 且不低于 2 万元，超过 20 万元交 10 万元", set()),
        ("罚款一亿元", {"100000000"}),
    ]
    for s, exp in cases:
        got = m.cn_money_values(s)
        if got != exp:
            raise SystemExit("P36 金额折叠断言失败: %r got=%s exp=%s" % (s, got, exp))
    print("P36 金额折叠行为断言 4/4 PASS")


def _assert_localized_date_years():
    """REG305 回流：合法本地化日期不误报，超长代码不得被当日期放行缺年。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_date_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    want = {"2006", "2018", "2019"}
    cases = [
        ("1242006", "2006"),      # 12.4.2006
        ("192006", "2006"),       # 1.9.2006
        ("232019", "2019"),       # 2.3.2019
        ("29042006", "2006"),     # 29.04.2006
        ("01092006", "2006"),     # 01.09.2006
        ("20060412", "2006"),     # 2006.04.12
        ("20180319", "2018"),     # 2018.03.19
        ("2006429", "2006"),      # 2006.4.29
        ("290406", "2006"),       # 29.04.06（两位年份）
    ]
    for tok, year in cases:
        toks, years = m.localized_date_years({tok}, want)
        if toks != {tok} or years != {year}:
            raise SystemExit("P36 日期补位断言失败: %s got=(%s,%s) exp=(%s,%s)"
                             % (tok, sorted(toks), sorted(years), tok, year))
    if m.localized_date_years({"120061234"}, want) != (set(), set()):
        raise SystemExit("P36 日期补位误把 9 位代码当日期")
    print("P36 本地化日期行为断言 10/10 PASS")


def mutate_local_unit_money_wrong(work):
    # REG304：母版「1万元/5万元」折出 want={10000,50000}；hu 译语写「9 ezer /
    # 40 ezer」（9千/4万，折出 9000/40000）→ 仍应报缺 10000/50000 的 error。
    _append_reg(work, "zh", "第六十五条 处一万元以上五万元以下罚款。")
    _append_reg(work, "hu",
                "65. cikk. Bírság 9 ezer és 40 ezer jüan között szabható ki.")


def _assert_local_unit_faces():
    """REG304：译语本语千/万单位词面折成与母版 want 对齐的等价面组。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_unit_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        ("10 ezer jüan", {"10000"}),
        ("50 tisuća juana", {"50000"}),
        ("10 тисяч юанів", {"10000"}),
        ("10 хиляди юана", {"10000"}),
        ("1 หมื่นหยวน", {"10000"}),
        ("50 riba yuan", {"50000"}),
        ("10 آلاف يوان", {"10000"}),
        ("1만원", {"10000"}),
        ("10 ათას იუანი", {"10000"}),
        ("5 ezer jüan", {"5000"}),
    ]
    for s, exp in cases:
        got = m.local_unit_faces(s)
        if not exp.issubset(got):
            raise SystemExit("P36 单位词面断言失败: %r got=%s exp⊆%s"
                             % (s, sorted(got), sorted(exp)))
    if m.local_unit_faces("10 ezer jüan 8999") & {"8999"}:
        raise SystemExit("P36 单位词面误折无关数字")
    print("P36 本语单位词面断言 7/7 PASS")


def _assert_cn_year_fold():
    """REG308：母版中文汉字年份（含 ○/〇）折成 4 位阿拉伯年份。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_year_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        ("二○○三年八月十八日", {"2003"}),
        ("二〇〇四年一月一日", {"2004"}),
        ("一九九九年五月一日", {"1999"}),
        ("二千零三年", set()),   # 非常用 4 位写法不折，避免误伤
    ]
    for s, exp in cases:
        got = m.cn_year_fold(s)
        if exp and not exp.issubset(got):
            raise SystemExit("P36 中文年份断言失败: %r got=%s exp⊆%s"
                             % (s, sorted(got), sorted(exp)))
    if m.cn_year_fold("一二三四年") & {"1234"}:
        raise SystemExit("P36 中文年份误折越界年份 1234")
    print("P36 中文年份折叠断言 4/4 PASS")


def _assert_million_unit_faces():
    """REG310 回流：百万单位词面折成 1000000/100000，写错金额仍不折。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_million_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        ("1 million yuan", {"1000000"}),
        ("1 Million Yuan", {"1000000"}),
        ("1 million de yuans", {"1000000"}),
        ("1 millón de yuanes", {"1000000"}),
        ("1 miljoen yuan", {"1000000"}),
        ("1 miliona juanów", {"1000000"}),
        ("до 1 миллиона юаней", {"1000000"}),
        ("di bawah 1 juta yuan", {"1000000"}),
        ("dưới 1 triệu nhân dân tệ", {"1000000"}),
        ("10 लाख युआन", {"1000000"}),
        ("1 мільёна юаняў", {"1000000"}),
        ("10 লক্ষ ইয়ান", {"1000000"}),
        ("1 میلیون یوآن", {"1000000"}),
        ("1 მილიონ იუანამდე", {"1000000"}),
        ("මිලියන 1ක්", {"1000000"}),
        ("yuan milioni 1", {"1000000"}),
        ("1 மில்லியன் யுவான்", {"1000000"}),
        ("1 ملین یوآن", {"1000000"}),
    ]
    for s, exp in cases:
        got = m.local_unit_faces(s)
        if not exp.issubset(got):
            raise SystemExit("P36 million unit assert failed: %r got=%s exp=%s"
                             % (s, sorted(got), sorted(exp)))
    if m.local_unit_faces("9 million yuan") & {"1000000"}:
        raise SystemExit("P36 million unit wrongly folded 9 million")
    print("P36 million unit asserts 18/18 PASS")


def mutate_cn_qian_money_missing(work):
    # REG311 回流：母版「五千元」折进 want 后，译语把 5000 写成 500 仍须报缺号
    # error（旧正则折不出 5000，此注入只会落 warning，臂即失效）。
    _append_reg(work, "zh", "第三十四条 处五千元以上五万元以下罚款。")
    _append_reg(work, "fr", "Article 34. Une amende de 500 à 50 000 yuans.")


def _assert_cn_qian_money_fold():
    """REG311：金额字符类补「千」后 五千/一千 折出整值，阿拉伯面仍不折。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "numbers-code-identity.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "numbers-code-identity.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "numbers-code-identity.py")
    sp = importlib.util.spec_from_file_location("p36_qian_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        ("处五千元以上五万元以下罚款", {"5000", "50000"}),
        ("处一千元以上一万元以下罚款", {"1000", "10000"}),
        ("处二百元以上二千元以下罚款", {"200", "2000"}),
        ("处一千万元", {"10000000"}),
        ("处五千万元以下罚款", {"50000000"}),
        ("处5000元以上3万元以下罚款", set()),
        ("第二十四条 本条自二○二六年一月一日起施行", set()),
    ]
    for s, exp in cases:
        got = m.cn_money_values(s)
        if got != exp:
            raise SystemExit("P36 千位金额断言失败: %r got=%s exp=%s"
                             % (s, sorted(got), sorted(exp)))
    print("P36 千位金额折叠断言 7/7 PASS")


if __name__ == "__main__":
    _assert_no_arabic_wan_fold()
    _assert_localized_date_years()
    _assert_local_unit_faces()
    _assert_million_unit_faces()
    _assert_cn_year_fold()
    _assert_cn_qian_money_fold()
    raise SystemExit(H.main([
        ("P36", mutate, "fr 编码 1210 写成 1021"),
        ("P36", mutate_official_extra, "官方块多插 244（母版无数字）", "regulation"),
        ("P36", mutate_cn_money_missing, "中文金额折叠后漏写 10000 仍报缺号", "regulation"),
        ("P36", mutate_localized_date_wrong_year,
         "本地化日期错年 2005 仍报缺 2006", "regulation"),
        ("P36", mutate_local_unit_money_wrong,
         "hu 本语千单位词金额写错（9/40千）仍报缺 10000/50000", "regulation"),
        ("P36", mutate_cn_qian_money_missing,
         "母版「五千元」折出 5000 后译语写 500 仍报缺号", "regulation"),
    ]))
