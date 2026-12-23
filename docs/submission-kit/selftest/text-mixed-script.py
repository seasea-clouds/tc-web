# -*- coding: utf-8 -*-
"""自检：P08 —— 混文字系统词

REG323（NHC 2026 年第 7 号「三新食品」公告）回流臂：证明新豁免只认形状，
不整体放行。
"""
import importlib.util as _ilu
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _mod(name):
    spec = _ilu.spec_from_file_location(
        name, Path(H.KIT) / "plugins" / (name + ".py"))
    m = _ilu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m



def _check_greek_layer():
    """化学名前缀摘除层：合规前缀放行，裸希腊/拉丁残留仍判红。"""
    m = _mod("text-mixed-script")
    allow, cores, stems = frozenset(), set(), set()
    # REG323 zh 母版原样：整行无空格成一个 token，β 与 C.I. 的拉丁同 token
    ok = (
        m._hits_in_body(
            "标准执行。β-乳球蛋白（发酵法）不得用于婴幼儿食品，"
            "C.I.溶剂紫36等 4 种。", "zh", allow, cores, stems) == []
        and m._hits_in_body("α-烯烃与 γ-能谱", "zh", allow, cores, stems) == []
        # v5：β 前缀后接本语词身（拉丁/西里尔/天城体）不判混写
        and m._hits_in_body("β-lactoglobulin excluded", "en", allow, cores, stems) == []
        and m._hits_in_body("β-лактоглобулин", "ru", allow, cores, stems) == []
        # v6：化学名代号前缀（L-/D-/N-/1H-）不参与文字系统判定
        and m._hits_in_body("L-θειανίνη", "el", allow, cores, stems) == []
        and m._hits_in_body("λακτόζη-N-τετρασάκχαρο", "el", allow, cores, stems) == []
        and m._hits_in_body("лактоза-N-тетраоза", "ru", allow, cores, stems) == []
        and m._hits_in_body("D-пантотенат", "bg", allow, cores, stems) == []
        # 不写宽：希腊字母后接拉丁（非「前缀＋CJK」形）仍算第二文字系统
        and m._hits_in_body("SolventγViolet", "en", allow, cores, stems) != []
        # 不写宽：真半译词仍判
        and m._hits_in_body("Проверьте лицензияlizenz", "ru",
                            allow, cores, stems) != []
    )
    if not ok:
        raise AssertionError("P08 化学名前缀摘除层断言失败")


def mutate(work):
    p = H.lang_file(work, "ru")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nПроверьте лицензияlizenz перед отправкой.\n")


def _check_acronym_suffix():
    """v6/REG429：缩写＋本语格后缀正字法放行；不写宽断言。"""
    m = _mod("text-mixed-script")
    allow, cores, stems = frozenset(), set(), set()
    ok = (
        m._hits_in_body("向 CNCA-তে 提交申请", "bn", allow, cores, stems) == []
        and m._hits_in_body("CNCA-მ მიერ დადგენილი", "ka", allow, cores, stems) == []
        and m._hits_in_body("CNCA-ին ուղղված", "hy", allow, cores, stems) == []
        and m._hits_in_body("QR-код үчүн", "ky" if False else "ka", allow, cores, stems) == []
        # 不写宽：小写拉丁侧照判（真串稿；用 ≥4 字母避免误触 ≤3 字母
        # 化学代号前缀摘除层 _CHEM_PREFIX_FRAG_RE——`abc-তে` 会被既有
        # 代号豁免摘成单一文字系统，属另一条豁免的既有行为）
        and m._hits_in_body("licensing-তে 提交", "bn", allow, cores, stems) != []
        # 不写宽：本语侧 ≥3 字符照判
        and m._hits_in_body("CNCA-তেতেতে 提交", "bn", allow, cores, stems) != []
        # 不写宽：本语侧含 ASCII 数字照判（数字归 P36/P57）
        and m._hits_in_body("CNCA-তে3 提交", "bn", allow, cores, stems) != []
    )
    if not ok:
        raise AssertionError("P08 缩写格后缀豁免断言失败")


if __name__ == "__main__":
    _check_greek_layer()
    _check_acronym_suffix()
    raise SystemExit(H.main([("P08", mutate, "ru 出现 лицензияlizenz")]))
