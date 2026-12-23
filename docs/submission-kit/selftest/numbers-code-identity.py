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
    # REGF08 回流（2026-12-17）：韩语「천/만/억」作词首（천연꿀＝天然蜂蜜）时
    # 不是数量单位，不得折出母版没有的假巨数；母版要的面（3만원）必须保留。
    ko_glued = "꿀은 04090000 천연꿀로 목록에 등재되어 있습니다"
    if "4090000000" in m.unit_faces_guarded(ko_glued, {"04090000"}):
        raise SystemExit("P36 韩语粘连词首「천연」被当成数量单位，折出假巨数")
    if "30000" not in m.unit_faces_guarded("가격은 3만원입니다", {"30000"}):
        raise SystemExit("P36 母版要的「3만원」被粘连防护误删")
    if "10000" not in m.unit_faces_guarded("가격은 1만원입니다", set()):
        raise SystemExit("P36 边界干净的「1만원」被误删")
    print("P36 本语单位词面断言 7/7 + 韩语粘连防护 3/3 PASS")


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


def _assert_money_word_presence():
    """站方 11-29 回流：文字数词金额检测——有金额词为真，无则假。"""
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
    sp = importlib.util.spec_from_file_location("p36_money_word", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    yes = [
        "a fine of ten thousand yuan shall be imposed",
        "Eine Geldstrafe von zehntausend Yuan",
        "一万元以上三万元以下罚款",
        "五百元の保税注文",
        "'n bestelling van vyfhonderd yuan",
        # REG337 回流：本语 yuan 音译正形（bn/ca/hi/ne/th）
        "পঞ্চাশ হাজার ইয়ান জরিমানা",
        "una multa de deu mil iuan",
        "पचास हज़ार युआन जुर्माना",
        "पचास हजार युआन जरिवाना",
        "ปรับตั้งแต่ห้าหมื่นหยวนถึงหนึ่งแสนหยวน",
    ]
    no = ["no relevant amount here", "Article 12. The rules apply."]
    for s in yes:
        if not m._money_present(s):
            raise SystemExit("P36 金额词检测假阴性: %r" % s)
    for s in no:
        if m._money_present(s):
            raise SystemExit("P36 金额词检测假阳性: %r" % s)
    print("P36 金额词在场断言 %d/%d PASS" % (len(yes), len(yes) + len(no)))


def mutate_money_wrong_digit(work):
    """站方 11-29 回流负向臂：母版中文金额一万元，译语把 10000 写成 1000，
    虽有金额词 yuan 但数字写错——近形多出仍须报 error（防线不削弱）。"""
    _append_reg(work, "zh", "第六十六条 处一万元以上三万元以下罚款。")
    _append_reg(work, "fr",
                "Article 66. Une amende de 1000 a 30000 yuan est infligee.")


def _p36_module():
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
    sp = importlib.util.spec_from_file_location("p36_glue_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _assert_ordinal_glue():
    """REG311 回流：条号与千分位金额粘连的拆分放行，以及三条硬条件的负向。"""
    m = _p36_module()
    # 母版块首条号
    ord_cases = [
        ("第八十一条　对违法单位处以30万元以上罚款", "81"),
        ("第十条　本条例所称特殊食品", "10"),
        ("第一章　总则", "1"),
        ("本条例自2019年12月1日起施行", ""),
    ]
    for s, exp in ord_cases:
        got = m.block_ordinal(s)
        if got != exp:
            raise SystemExit("P36 条号提取断言失败: %r got=%r exp=%r" % (s, got, exp))

    want = {"300000", "300"}
    # (a)(b)(c) 全成立 → 移出粘连串、补回拆分面
    drop, add = m.ordinal_glue({"81300000"}, want,
                               "Հոդված 81 300 000 յուանից բարձր", "81")
    if drop != {"81300000"} or add != {"300000", "300"}:
        raise SystemExit("P36 条号粘连放行失败: drop=%s add=%s" % (sorted(drop), sorted(add)))
    # 尾串是 3 位分组（无万位）同样放行
    drop, add = m.ordinal_glue({"12500"}, {"500"}, "Հոդված 12 500 յուանից", "12")
    if drop != {"12500"} or add != {"500"}:
        raise SystemExit("P36 三位粘连放行失败: drop=%s add=%s" % (sorted(drop), sorted(add)))
    # 负向 1：金额真写错（400 000 不在 want）→ 不放行
    if m.ordinal_glue({"81400000"}, want, "Հոդված 81 400 000 յուանից", "81") != (set(), set()):
        raise SystemExit("P36 粘连放行削弱了错金额防线")
    # 负向 2：条号不是块内首个数字（句中引用）→ 不放行
    if m.ordinal_glue({"81300000"}, want,
                      "Կանոնը կիրառվում է 500 դեպքում, Հոդված 81 300 000", "81") != (set(), set()):
        raise SystemExit("P36 非块首条号被误放行")
    # 负向 3：粘连串本身就是母版值 → 不动
    if m.ordinal_glue({"81300000"}, {"81300000"}, "Հոդված 81 300 000", "81") != (set(), set()):
        raise SystemExit("P36 误把母版值当粘连串移出")
    # 负向 4：条号与母版 N 不符 → 不放行
    if m.ordinal_glue({"82300000"}, want, "Հոդված 82 300 000", "81") != (set(), set()):
        raise SystemExit("P36 条号不符仍放行")
    print("P36 条号粘连断言 4/4 + 负向 4/4 PASS")


def _assert_th_buddhist_year():
    """A-10 阶段 3 回流：th 佛历年份（公历+543）放行；真错年份/非年份仍红。"""
    m = _p36_module()
    want = {"2026", "27"}
    # 佛历 2569 = 公历 2026（母版 want 含 2026）→ 放行
    if not m._th_buddhist_year("2569", want):
        raise SystemExit("P36 佛历 2569 未放行（对应公历 2026）")
    # 佛历年份但母版没有对应公历 → 不放行（真补错年份）
    if m._th_buddhist_year("2568", want):
        raise SystemExit("P36 佛历 2568 被误放行（母版无 2025）")
    # 非 4 位数字 → 不放行
    if m._th_buddhist_year("27", want):
        raise SystemExit("P36 非 4 位数字被误放行")
    # 非数字 → 不放行
    if m._th_buddhist_year("abc", want):
        raise SystemExit("P36 非数字被误放行")
    print("P36 佛历年份断言 1/4 + 负向 3/3 PASS")


def mutate_glue_amount_wrong(work):
    """REG311 回流负向臂：hy 条号与金额粘连（`Հոդված 81 400 000`），
    金额本身写错（母版 30 万 = 300000）——拆分放行不得掩盖真错，仍报缺号 error。"""
    _append_reg(work, "zh", "第八十一条　对违法单位或者个人处以30万元以上罚款的，由设区的市级以上部门决定。")
    _append_reg(work, "hy", "Հոդված 81 400 000 յուանից բարձր տուգանքները սահմանում է մարմինը։")




def _assert_cn_ordinal_faces():
    """REG364 回流：译语汉字数字条号（第百二十六条）折成 126，进 got 等价面。"""
    m = _p36_module()
    yes = [("第百二十六条第一項", {"126"}), ("第一百二十五条", {"125"}),
           ("第百二十六条の規定", {"126"})]
    for s, exp in yes:
        got = m.cn_ordinal_faces(s)
        if not exp.issubset(got):
            raise SystemExit("P36 汉字条号断言失败: %r got=%s exp⊆%s" % (s, sorted(got), sorted(exp)))
    # 负向 1：两位条号不在 P36 射程（want 只含 3 位以上标识）
    if m.cn_ordinal_faces("第二十四条"):
        raise SystemExit("P36 汉字条号误折两位条号")
    # 负向 2：非条号（章节）不折
    if m.cn_ordinal_faces("第一章"):
        raise SystemExit("P36 汉字条号误折章节")
    # 负向 3：条号写错（写成百二十七）不得折出 126
    if "126" in m.cn_ordinal_faces("第百二十七条"):
        raise SystemExit("P36 汉字条号误把百二十七折成 126")
    print("P36 汉字条号断言 3/3 + 负向 3/3 PASS")


def _assert_date_hint():
    """FEEDBACK 2026-12 回流：缺日期锚报错附「本语完整日期形、勿 ISO 括注」提示。"""
    m = _p36_module()
    yes = [
        ("第二十八条 本公告自2026年9月28日起施行。", {"2026"}),
        ("公告日期：2026-09-28。", {"2026"}),
        ("Announcement of 2026/9/28", {"2026"}),
    ]
    for s, miss in yes:
        h = m.date_hint(s, miss)
        if not h or "P69" not in h:
            raise SystemExit("P36 日期锚提示断言失败(应提示): %r got=%r" % (s, h))
    no = [
        ("第二十八条 本公告自2026年9月28日起施行。", {"9610"}),
        ("本条规定按照有关要求执行。", {"2026"}),
    ]
    for s, miss in no:
        if m.date_hint(s, miss):
            raise SystemExit("P36 日期锚提示断言失败(不应提示): %r" % s)
    print("P36 日期锚提示断言 3/3 + 负向 2/2 PASS")


def mutate_date_missing(work):
    # v2.20：母版块含日期（2026年9月28日），fr 整段漏写日期 → 缺锚 error
    _append_reg(work, "zh", "第二十八条 本公告自2026年9月28日起施行。")
    _append_reg(work, "fr", "Article 28. Le présent avis entre en vigueur.")


def _assert_p36_message_hint():
    """消息内容断言：缺日期锚的报错必须附补法提示（防提示被改丢）。"""
    dest, work = H._copy_fixture("regulation")
    try:
        mutate_date_missing(work)
        hits = H._rules_hit(work, "P36")
        if not hits:
            raise SystemExit("P36 消息提示臂未报红")
        if not any("P69" in f.detail for f in hits):
            raise SystemExit("P36 缺锚消息未附日期补法提示: %s" % hits[0].detail)
    finally:
        H._archive(dest)
    print("P36 消息提示内容断言 PASS")


if __name__ == "__main__":
    _assert_no_arabic_wan_fold()
    _assert_localized_date_years()
    _assert_local_unit_faces()
    _assert_million_unit_faces()
    _assert_cn_year_fold()
    _assert_cn_qian_money_fold()
    _assert_money_word_presence()
    _assert_ordinal_glue()
    _assert_th_buddhist_year()
    _assert_cn_ordinal_faces()
    _assert_date_hint()
    _assert_p36_message_hint()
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
        ("P36", mutate_money_wrong_digit,
         "金额写错 1000（有金额词）近形多出仍报", "regulation"),
        ("P36", mutate_glue_amount_wrong,
         "hy 条号与金额粘连且金额写错（400 000）仍报缺 300000", "regulation"),
        ("P36", mutate_date_missing,
         "母版含日期 fr 漏写 → 缺锚 error 附补法提示", "regulation"),
    ]))
