# -*- coding: utf-8 -*-
"""自检：P19 —— 母版里的文号、限额、天数等整数编号，各语可用本族数字或数词书写，但不得缺项。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "zh")
    H.write_body(p, H.body_of(p) + "\n（依据 4321 号公告办理。）\n")


def _direct():
    """REG344 建议二（第 5 批）：数字＋本语千/万单位词面不判缺（直测）。"""
    import importlib.util
    here = Path(__file__).resolve()
    plug = here.parent.parent / "plugins" / "numbers-int-facts.py"
    spec = importlib.util.spec_from_file_location("p19_direct", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ok = True
    # be 译语写「30 тысяч юанаў」（＝30 000 元）；母版「3 万元」由
    # _CN_UNIT_RE 折出 30000 → 该值在译语 unit_faces 中 → 不报缺。
    master = "处以3万元罚款。"
    facts = m.extract_int_facts(master)
    if "30000" not in facts:
        print("  FAIL 母版万元折算面异常：%s" % facts)
        ok = False
    from core.consts import local_unit_faces
    faces = local_unit_faces("罚款 30 тысяч юанаў / 10 ezer / 5만원")
    want = {"30000", "10000", "50000"}
    if not want <= faces:
        print("  FAIL unit_faces 折算不全：%s" % sorted(faces))
        ok = False
    # 30000 在 unit_faces 中 → missing 过滤成立（run 层由 P19 行为臂覆盖）
    if "30000" not in faces:
        print("  FAIL be тысяч 面未折出 30000")
        ok = False
    print("  %-4s P19 千位单位词等价面直测" % ("OK" if ok else "FAIL"))
    return ok


if __name__ == "__main__":
    d = _direct()
    r = H.main([("P19", mutate, "母版里的文号、限额、天数等整数编号，各语可用本族数字或数词书写，但不得缺项。")])
    raise SystemExit(0 if (d and r == 0) else 1)
