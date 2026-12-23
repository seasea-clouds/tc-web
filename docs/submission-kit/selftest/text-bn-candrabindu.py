# -*- coding: utf-8 -*-
"""自检：P38 —— 孟加拉文裸辅音 + CANDRABINDU（REG321 回流版）

①注入真错形 শঁচ 报红、还原归零（原有臂）；
②负向：allow 词表词（পঁচিশ/পঁয়ত্রিশ/পঁয়তাল্লিশ）经 allow 机制 0 命中；
③负向：词表外真错形带 allow 仍命中（词表不放大豁免面）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402


def mutate(work):
    # শঁচ：裸辅音 শ(U+09B6) 紧跟 CANDRABINDU(U+0981)，码位形状不成立
    p = H.lang_file(work, "bn")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\nশঁচ যাচাই করুন।\n")


def _negative():
    """allow 词表机制纯函数断言（REG321 回流）。"""
    import importlib.util
    here = Path(__file__).resolve()
    root = here.parent.parent
    draft = here.parent.parent.parent / "tmp" / "rule-draft" / "plugin" / "text-bn-candrabindu.py"
    plug = draft if draft.exists() else root / "plugins" / "text-bn-candrabindu.py"
    spec = importlib.util.spec_from_file_location("_p38_mod", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    from plugins._health import _bn_chandrabindu_hits

    allow = ["পঁচিশ", "পঁয়ত্রিশ", "পঁয়তাল্লিশ"]
    ok = True
    # ② allow 词表词 0 命中
    src_ok = "第二十五条 正文写 পঁচিশ 的场合。\n下一行 পঁয়ত্রিশ ও পঁয়তাল্লিশ।\n"
    hits = _bn_chandrabindu_hits(src_ok, allow=allow)
    print("allow 词表词 0 命中:", "PASS" if not hits else "FAIL %r" % (hits,))
    ok &= not hits
    # ③ 词表外真错形仍命中（豁免面不放大）
    src_bad = "শঁচ যাচাই করুন।\n"
    hits2 = _bn_chandrabindu_hits(src_bad, allow=allow)
    print("词表外错形仍命中:", "PASS" if len(hits2) == 1 else "FAIL %r" % (hits2,))
    ok &= len(hits2) == 1
    # 无 allow 时词表词仍命中（证明静默来自词表而非形状巧合）
    hits3 = _bn_chandrabindu_hits(src_ok, allow=())
    print("无 allow 时词形命中（机制归因）:", "PASS" if len(hits3) >= 1
          else "FAIL（无 allow 却 0 命中，负向无效）")
    ok &= len(hits3) >= 1
    if not ok:
        raise SystemExit("P38 负向断言未全过")
    print("P38 负向断言 3/3 PASS")


if __name__ == "__main__":
    _negative()
    raise SystemExit(H.main([("P38", mutate, "bn 出现裸辅音+ঁ")]))
