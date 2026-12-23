# -*- coding: utf-8 -*-
"""自检：P42 —— 亚美尼亚语正文出现 ASCII 句点。
REG343 回流：十进制条款号 4.2.1 的点不误报；真句末 ASCII 句点照报。
v2.27（REG379 回流）：hy 章号序数点 `Գլուխ I.`～`VII.` 不误报；真句末句点照报。
v2.29（I-02 回流）：拉丁文号缩写 `nota n.23781` 的 n. 点不误报；独立 n. 与真句末点照报。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "hy")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nՓաստաթուղթը պատրաստ է.\n")


def _load_plugin():
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "language-hy-period.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "language-hy-period.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "language-hy-period.py")
    sp = importlib.util.spec_from_file_location("p42_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _assert_clause_exempt():
    from plugins._lang import _p42_hy_ascii_periods
    m = _load_plugin()
    cases = [
        ("4.2.1 Երբ ազգային, ճյուղային ստանդարտներ", 0),   # 多段条款号不误报
        ("8.1.1 Ներկրված սննդի պիտակը համապատասխանում է", 0),
        ("4.3.4.1 Բարդ հավելվածներ", 0),
        ("1.5 տոկոս", 0),                                  # 单段小数仍豁免
        ("Փաստաթուղթը պատրաստ է.", 1),                     # 真句末 ASCII 句点照报
        ("Սա է. դա է", 1),                                 # 句末点后接小写仍报
        # v2.27（REG379）：hy 章号序数点
        ("Գլուխ I. Ընդհանուր դրույթներ", 0),               # 章号 I. 不误报
        ("Գլուխ VII. Վերջին դրույթներ", 0),                # 章号 VII. 不误报
        ("Գլուխ III. Մաքսային ընթացակարգեր և պայմաններ", 0),
        # 章号点豁免、同块真句末句点照报（串内共 3 点：章号点豁免 + 2 真句末点）
        ("Գլուխ I. Ընդհանուր դրույթներ. This sentence ends wrong.", 2),
        ("Գլուխ II. Կիրառման ոլորտը. Սա սխալ է.", 2),
        ("Այս VIII. ընդհանուր դրույթ", 1),
        # v2.29（I-02）：拉丁文号缩写 nota n.<digit> 的 n. 点豁免
        ("նախարարության nota n.23781-ն է։", 0),
        ("nota n.23781-ի մոտեցմամբ հետ հաշվելիս", 0),
        ("nota n. 23781 համար", 0),                        # 点后有空格形也豁免
        # 负向：不是 nota 引导的独立 n. 不豁免；普通句末点照报
        ("Այս n. նշանակում է", 1),                         # 独立 n. 无 nota 仍报
        ("nota x.23781-ն է", 1),                           # 非 n 缩写不豁免
        ("Փաստաթուղթը պատրաստ է. Հաջորդը գալիս է", 1),   # 普通句末点照报
    ]
    for text, exp in cases:
        got = len(_p42_hy_ascii_periods(m._mask_clause_numbers(text)))
        if got != exp:
            raise SystemExit("P42 掩码断言失败: %r got=%d exp=%d"
                             % (text[:40], got, exp))
    print("P42 掩码行为断言 %d/%d PASS" % (len(cases), len(cases)))


_assert_clause_exempt()

if __name__ == "__main__":
    raise SystemExit(H.main([("P42", mutate, "hy 句末用 ASCII 句点")]))
