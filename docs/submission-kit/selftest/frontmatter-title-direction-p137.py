# -*- coding: utf-8 -*-
"""自检：P137 —— 法规标题方向一致性（warning）

注入：官方尺 zh title 设为「进境」向 + de title 设为反向形
`Importfrüchte aus China` → 必报红；还原归零。
负向：双向词（进出口/进出境）不触发；es 属格正形（未登记语向）不触发；
evaluate 纯函数对正形 title 0 命中。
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
    zh = H.lang_file(work, "zh", kind="regulation")
    H.patch_fm(zh, "title", "中国进境水果检验检疫监督管理办法")
    de = H.lang_file(work, "de", kind="regulation")
    H.patch_fm(de, "title", "Verordnung über Importfrüchte aus China")


def _negative():
    """负向形态：双向词跳过 + 正形 title 0 命中 + 未登记语向不报。"""
    import importlib.util
    here = Path(__file__).resolve()
    root = here.parent.parent
    draft = here.parent.parent.parent / "tmp" / "rule-draft" / "plugin" / "frontmatter-title-direction.py"
    plug = draft if draft.exists() else root / "plugins" / "frontmatter-title-direction.py"
    spec = importlib.util.spec_from_file_location("p137_neg", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    ok = True
    # ① 双向词不判
    d1 = m.direction_of("中华人民共和国进出口食品安全管理办法")
    d2 = m.direction_of("中华人民共和国进出境动植物检疫法")
    print("双向词 direction=None:", "PASS" if d1 is None and d2 is None
          else "FAIL (%r/%r)" % (d1, d2))
    ok &= d1 is None and d2 is None
    # ③ 单向判定正确
    d3 = m.direction_of("中国进境水果检验检疫监督管理办法")
    d4 = m.direction_of("中国出境水果检验检疫监督管理办法")
    print("单向判定 inbound/outbound:", "PASS"
          if d3 == "inbound" and d4 == "outbound"
          else "FAIL (%r/%r)" % (d3, d4))
    ok &= d3 == "inbound" and d4 == "outbound"
    # ② 正形 title（REG338 实存 17 语）0 命中——de inbound 词表编译后直测
    import re as _re
    from plugins import _lexicon  # noqa: F401  仅借路径；离线构造表
    inbound = {
        "en": [r"\bfrom\s+China\b"], "de": [r"\baus\s+China\b"],
        "nl": [r"\buit\s+China\b"], "af": [r"\buit\s+China\b"],
        "sv": [r"\bfrån\s+Kina\b"], "da": [r"\bfra\s+Kina\b"],
        "no": [r"\bfra\s+Kina\b"], "fi": [r"\bKiinasta\b"],
        "pl": [r"\bz\s+Chin\b"], "ru": [r"\bиз\s+Китая\b"],
        "uk": [r"\bз\s+Китаю\b"], "tr": [r"Çin['’]den"],
        "vi": [r"\btừ\s+Trung\s+Quốc\b"], "ja": [r"中国から"],
        "ko": [r"중국에서"], "th": [r"จากจีน"], "bn": [r"চীন\s*থেকে"],
    }
    table = m._compile_map(inbound)
    good = {
        "zh": "中国进境水果检验检疫监督管理办法",
        "en": "Measures for the Quarantine Inspection and Supervision of "
              "Fruits Imported into China",
        "de": "Maßnahmen zur Quarantäne und Überwachung eingeführter "
              "Früchte in China",
        "es": "Medidas de Cuarentena Inspección y Supervisión de Frutas "
              "Importadas a China",
        "fr": "Mesures de quarantaine d'inspection et de contrôle des "
              "fruits importés en Chine",
        "ja": "中国向け輸入果物検疫検査監督管理法",
        "ko": "중국 수입 과일 검역 검사 및 감독 관리 규정",
        "hi": "चीन में आयातित फलों का पादप संगरोध निरीक्षण और पर्यवेक्षण उपाय",
    }
    hits = m.evaluate(good["zh"], good, table)
    print("REG338 正形 8 语 0 命中:", "PASS" if not hits else "FAIL %r" % hits)
    ok &= not hits
    # 反向注入必命中
    bad = dict(good)
    bad["de"] = "Maßnahmen für Importfrüchte aus China"
    hits2 = m.evaluate(bad["zh"], bad, table)
    print("de 反向形必命中:", "PASS"
          if hits2 == [("de", "\\baus\\s+China\\b")] else "FAIL %r" % hits2)
    ok &= hits2 == [("de", "\\baus\\s+China\\b")]
    if not ok:
        raise SystemExit("P137 负向断言未全过")
    print("P137 负向断言 3/3 PASS")


if __name__ == "__main__":
    _negative()
    raise SystemExit(H.main([("P137", mutate,
                              "进境篇 de 标题 aus China 反向形报红",
                              "regulation")]))
