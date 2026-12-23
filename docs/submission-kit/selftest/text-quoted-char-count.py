# -*- coding: utf-8 -*-
"""自检：P196 —— 引号内字串的「N 个字」标称与实际字符数不符（zh/ja/ko）。
注入臂：insight 官方尺 zh 正文追加一条标称错的引文 → 必须报；还原 → 归零。
单元臂：直调 run()，断言真偏差报、正确计数不报、非射程语向不判。"""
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

NAME = "text-quoted-char-count.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "zh", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n别只写「饲料添加剂品种目录」五个字了事。\n")


def _load():
    sp = importlib.util.spec_from_file_location("p196_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-p196"
        langs = ("zh", "ja", "ko", "en")

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return [
                    "别只写「饲料添加剂品种目录」五个字了事。",   # 9 字 vs 五 → 报
                    "母版写「冻干」两个字，这句是对的。",          # 2 字 vs 两 → 不报
                    "链接 [「四个字」四个字](/zh/packages/) 里的引号不计。",
                ]
            if lg == "ja":
                return [
                    "営業担当が「フリーズドライ」の四文字を見て判断した。",  # 7 vs 四 → 报
                    "「冷凍」の二文字で足りる。",                            # 2 vs 二 → 不报
                ]
            if lg == "ko":
                return [
                    "「동결건조사료」4글자만 보고 판단했다.",   # 6 vs 4 → 报
                    "「동결건조」4글자면 충분하다.",             # 4 vs 4 → 不报
                ]
            # 射程外语向：拉丁语向按 characters 计字不在本判据内
            return ["Write the four characters 「abcd」 in the form."]

        @staticmethod
        def body(lg):
            return "\n\n".join(_Art.blocks(lg))

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, msg))

    m.run(_View(), emit)
    locs = [l for l, _ in out]
    if not any(l.startswith("zh/") for l in locs):
        raise SystemExit("P196 单元臂：zh 标称 5 字实为 9 字未报")
    if not any(l.startswith("ja/") for l in locs):
        raise SystemExit("P196 单元臂：ja 标称四文字实为 7 假名未报")
    if not any(l.startswith("ko/") for l in locs):
        raise SystemExit("P196 单元臂：ko 标称 4글자实为 6 字未报")
    if any(l.startswith("en/") for l in locs):
        raise SystemExit("P196 单元臂：拉丁语向不在射程内，不应报")
    zh_msg = [msg for l, msg in out if l.startswith("zh/")][0]
    if "冻干" in zh_msg:
        raise SystemExit("P196 单元臂：正确计数「冻干」两个字不应命中：%s" % zh_msg)
    if "四个字" in zh_msg:
        raise SystemExit("P196 单元臂：链接目标内的引文不应计入：%s" % zh_msg)
    ja_msg = [msg for l, msg in out if l.startswith("ja/")][0]
    if "冷凍" in ja_msg:
        raise SystemExit("P196 单元臂：正确计数「冷凍」の二文字不应命中：%s" % ja_msg)
    ko_msg = [msg for l, msg in out if l.startswith("ko/")][0]
    if "「동결건조」" in ko_msg:
        raise SystemExit("P196 单元臂：正确计数 4글자不应命中：%s" % ko_msg)
    print("  报点样例：%s" % ja_msg[:140])
    print("P196 单元臂 PASS（zh/ja/ko 真偏差命中 + 正确计数放行 + 射程外语向不判）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P196", mutate, "zh 引文标称字数与字符数不符", "insight")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())