# -*- coding: utf-8 -*-
"""P145 v3 自检：锚数值 / 块级阿拉伯归一 / 废次数相等 / 数词化与丢数。

两种运行形态：
  * 包外草稿：本文件在 tmp/rule-draft/selftest/，插件在上级
    tmp/rule-draft/numbers-statutory-periods.py；
  * 导入后：本文件被复制到 submission-kit/selftest/，加载 plugins/ 正式件。
H.main 端到端臂在官方尺副本上注入「九个月」（汉字母版、译文缺值 → missing）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _find_kit():
    # 已安装形态：selftest 的上级就是 submission-kit（含 submit.py）。
    if (_HERE.parent / "submit.py").exists():
        return _HERE.parent
    # 包外草稿：向上找 submission-kit/submit.py。
    for p in [_HERE, *_HERE.parents]:
        if (p / "submission-kit" / "submit.py").exists():
            return p / "submission-kit"
        if (p / "submit.py").exists():
            return p
    raise RuntimeError("找不到 submission-kit 根")


_KIT = _find_kit()
if str(_KIT) not in sys.path:
    sys.path.insert(0, str(_KIT))
sys.path.insert(0, str(_KIT / "selftest"))
import _harness as H  # noqa: E402

if (_HERE.parent / "submit.py").exists():
    _PLUG = _KIT / "plugins" / "numbers-statutory-periods.py"
else:
    _PLUG = _HERE.parent / "numbers-statutory-periods.py"
_spec = importlib.util.spec_from_file_location("p145_v3_under_test", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art:
    def __init__(self, zh_blocks, trans_blocks, lg="en"):
        self.is_reg = True
        self.master_lang = "zh"
        self.slug = "p145-selftest"
        self._zh = zh_blocks
        self._trans = {lg: trans_blocks}
        self.parsed = {lg: None}

    def blocks(self, lang):
        if lang == "zh":
            return self._zh
        return self._trans.get(lang, [])


class _View:
    def __init__(self, art):
        self.articles = [art]


def _run(zh, trans, lg="en"):
    art = _Art(zh, trans, lg)
    out = []
    M.run(_View(art),
          lambda rule, sev, target, detail: out.append((rule, sev, target, detail)))
    return out


def _direct():
    fails = []
    total = [0]

    def check(name, cond):
        total[0] += 1
        print("  %-4s %s" % ("OK" if cond else "FAIL", name))
        if not cond:
            fails.append(name)

    # ---- 母版取数：量词集合 / 条号排除 / 阈值 / 日期 / 习语 ----
    a = M.master_anchors("2个工作日内完成。")
    check("工作日锚点 (2,workday) 阿拉伯",
          a.get((2, "workday"), {}).get("arabic") is True)

    a = M.master_anchors("第九条 前七日内完成申报。")
    check("「前七日内」→(7,day) 汉字",
          a.get((7, "day"), {}).get("arabic") is False)

    check("第七条 不入数字集",
          M.master_anchors("第七条 申报应当符合下列规定。") == {})
    check("第7条 不入数字集",
          M.master_anchors("第7条 申报应当符合下列规定。") == {})
    check("第3款/第2项 不入数字集",
          M.master_anchors("依照本办法第3款、第2项办理。") == {})

    check("日期整串掩蔽（2025年5月1日）",
          M.master_anchors("自2025年5月1日起施行。") == {})
    check("汉字数字日期整串掩蔽（二○一一年四月二十八日，REG445 回流）",
          M.master_anchors("二○一一年四月二十八日印发《要点》。") == {})
    check("汉字数字日期整串掩蔽（二〇一八年十一月三十日）",
          M.master_anchors("二〇一八年十一月三十日公布。") == {})
    _real = M.master_anchors("前七日内、两年内、2个工作日内办结。")
    check("真法定期限不被日期掩蔽吞掉（前七日内 / 两年内 / 2个工作日）",
          sorted((k, v["arabic"]) for k, v in _real.items())
          == [((2, "workday"), True), ((2, "year"), False), ((7, "day"), False)])
    check("中文序数习语「下一日/最后一月」屏蔽",
          M.master_anchors("自下一日开始计算，以该月最后一月为限。") == {})

    check("≥10 不抽（24小时以前 / 十五个工作日）",
          M.master_anchors("24小时以前送达；十五个工作日内办结。") == {})

    # ---- decide 状态矩阵 ----
    check("digit：2 years 命中",
          M.decide("en", "within 2 years", 2, True)[0] == "digit")
    check("全角 ２ 归一命中",
          M.decide("fr", "dans ２ ans", 2, True)[0] == "digit")
    check("汉字母版+数词 → word_ok（two）",
          M.decide("en", "within two years", 2, False)[0] == "word_ok")
    check("阿拉伯母版+数词 → word_converted（two）",
          M.decide("en", "within two years", 2, True)[0] == "word_converted")
    check("丢数（无数字无数词，词表覆盖）→ missing",
          M.decide("en", "within the prescribed period", 2, True)[0]
          == "missing")
    check("词表不覆盖语向 → unknown 静默",
          M.decide("xx", "no digits or words here", 2, True)[0]
          == "unknown")

    # ---- 端到端 run：硬性正例臂（不得报）----
    check("正例 2 years 不报",
          _run(["2年内完成。"], ["within 2 years."]) == [])
    check("正例 deux ans（汉字母版）不报",
          _run(["前两年内完成。"], ["dans les deux ans."], "fr") == [])
    check("正例 zwei Jahre（汉字母版）不报",
          _run(["前两年内完成。"], ["innerhalb von zwei Jahren."], "de") == [])
    check("正例 2 лет（俄文数字）不报",
          _run(["2年内完成。"], ["в течение 2 лет."], "ru") == [])
    check("正例 ２ ans 全角不报",
          _run(["2年内完成。"], ["dans ２ ans."], "fr") == [])
    check("正例 2 个工作日不报",
          _run(["2个工作日内完成。"], ["within 2 working days."], "en") == [])

    # ---- 硬性反例臂（必须报，且报点含数值+量词+句摘录）----
    out = _run(["2年内完成申报手续。"], ["within two years."])
    check("反例 two years 报 1 条", len(out) == 1)
    if out:
        d = out[0][3]
        check("报点含数值 2 / 量词 年 / 母版句 / 译文句",
              ("2" in d and "年" in d and "母版句" in d and "译文句" in d
               and "two" in d))
        check("报点不是裸标签（长度与摘录）",
              len(d) > 30 and "申报手续" in d)

    out = _run(["2年内完成申报手续。"], ["within the prescribed period."])
    check("反例 丢数 报 1 条", len(out) == 1)
    if out:
        d = out[0][3]
        check("丢数报点含 2/年/母版句/译文块",
              ("2" in d and "年" in d and "母版句" in d
               and ("译文块" in d or "译文句" in d)))

    # ---- 次数相等已废：块级去重，不比较出现次数 ----
    check("两处「两年」对一处 two years 不报（汉字）",
          _run(["前两年内抽样，如两年内发现问题。"],
               ["within two years."]) == [])
    check("两处「2年」对一处 2 years 不报（阿拉伯，块级数字命中）",
          _run(["2年内抽样，如2年内发现问题。"],
               ["within 2 years."]) == [])

    # ---- REG371 回归：汉字母版「七日」+ 各语数词/屈折/语序 ----
    reg371 = [
        ("en", "within seven days"),
        ("az", "yeddi gün öncə"),
        ("ca", "els set dies anteriors"),
        ("ka", "შვიდი დღით ადრე"),
        ("si", "දින හතකට පෙර"),
        ("fr", "dans les sept jours"),
        ("de", "innerhalb von sieben Tagen"),
    ]
    for lg, tx in reg371:
        check("REG371 汉字七日 %s 不报" % lg,
              _run(["第九条 前七日内完成申报。"], [tx], lg) == [])

    # ---- REG371/REG364 屈折/双数/名词类一致/语序回归（汉字母版）----
    infl = [
        ("be", "前七日内", "на працягу сямі дзён"),
        ("be", "五个工作日内", "на працягу пяці рабочых дзён"),
        ("fi", "五个工作日内", "viiden työpäivän kuluessa"),
        ("ru", "五个工作日内", "в течение пяти рабочих дней"),
        ("ru", "六个月内", "в течение шести месяцев"),
        ("ru", "二年内", "не менее двух лет"),
        ("ar", "二年内", "لا تقل عن سنتين"),
        ("sl", "六个月内", "v šestih mesecih"),
        ("sl", "二年内", "najmanj dve leti"),
        ("sw", "六个月内", "miezi sita"),
        ("sw", "二年内", "miaka miwili"),
    ]
    for lg, zh, tx in infl:
        check("屈折/一致 %s「%s」不报" % (lg, zh),
              _run([zh + "完成。"], [tx + "."], lg) == [])

    # 屈折词形匹配不得做无边界前缀：семье（家庭）不得被当成 семь/семи。
    _st, _w = M.decide("ru", "в семье", 7, False)
    check("ru 前缀误伤防护（семье 不识别为 7）", _w is None and _st != "word_ok")
    _st2, _w2 = M.decide("en", "twenty items", 2, True)
    check("en 前缀误伤防护（twenty 不识别为 two）", _w2 is None and _st2 != "word_converted")

    # ---- 真丢数仍报（汉字母版、译文彻底缺值）----
    out = _run(["七日内完成申报。"], ["the declaration shall be submitted."])
    check("汉字七日但译文彻底丢数 → missing 报", len(out) == 1)

    # ---- REG393 v5 回流：屈折/双数不等同「数词化」；量词表未覆盖不落 missing ----
    check("ar 双数 سنتين（2年）不判数词化",
          M.decide("ar", "خلال سنتين من زوال العائق", 2, True)[0] == "word_ok")
    check("ar 双数 شهرين（2个月）不判数词化",
          M.decide("ar", "خلال شهرين من تاريخ الاستلام", 2, True)[0] == "word_ok")
    check("workday 词表未覆盖语向（af）值1 → unknown 静默",
          M.decide("af", "die volgende dag", 1, True, "workday")[0] == "unknown")
    check("REG393 af「第一个工作日」不报",
          _run(["期限届满日是法定休假日的，以休假日后的第一个工作日为期限届满日。"],
               ["Waar ’n tydperk in jare of maande bereken word, is die "
                "ooreenstemmende dag in die laaste maand die vervaldatum."],
               "af") == [])
    check("REG393 ja「翌日から起算／最初の就業日」不报",
          _run(["期限届满日是法定休假日的，以休假日后的第一个工作日为期限届满日。"],
               ["期限満了日が法定休日であるものは、休日後の最初の就業日を期限満了日とする。"],
               "ja") == [])

    print("  %-4s P145 v5 直测：%d 项，FAIL %d"
          % ("OK" if not fails else "FAIL", total[0], len(fails)))
    return not fails


def mutate(work):
    # 期限注入：译文同块缺 9/nine → missing 红；还原归零。
    p = H.lang_file(work, "zh", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n（自检验收期限：九个月。）\n")


if __name__ == "__main__":
    direct_ok = _direct()
    e2e = H.main([("P145", mutate, "<10 法定期限译文丢数须报", "regulation")])
    raise SystemExit(0 if (direct_ok and e2e == 0) else 1)
