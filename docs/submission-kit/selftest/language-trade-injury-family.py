# -*- coding: utf-8 -*-
"""自检：L10 —— 保障措施条目误用反补贴/反倾销「实质损害」词族

纯函数直测覆盖：法规族识别、禁用词形命中、上下文白名单、未入表语向不误报；
台架注入覆盖：保障措施母版 + en 正文 material injury 报红，还原归零。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
import _harness as H  # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "l10", KIT / "plugins" / "language-trade-injury-family.py")
L10 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L10)

FORBIDDEN = {
    "en": ["material injury"],
    "de": ["materielle Schädigung"],
    "fr": ["dommage matériel"],
}
ALLOW = {"en": ["substantial interest"]}


def _direct():
    ok = True

    zh_sg = "中华人民共和国保障措施条例。"
    zh_ad = "中华人民共和国反倾销条例。"

    # 1) 保障措施条目 en 出现 material injury → 命中
    hits = L10.evaluate(zh_sg, "en",
                        "The industry suffered material injury.",
                        FORBIDDEN, ALLOW)
    want = ["material injury"]
    print("  %-4s 保障措施 en 命中 material injury：%s"
          % ("OK" if hits == want else "FAIL", hits))
    ok &= hits == want

    # 2) 白名单语境：substantial interest 不算命中（同词形无关用法）
    hits = L10.evaluate(zh_sg, "en",
                        "Members with substantial interest in the industry.",
                        FORBIDDEN, ALLOW)
    print("  %-4s substantial interest 放行：%s" % ("OK" if not hits else "FAIL", hits))
    ok &= not hits

    # 3) 反倾销母版：即便译文有 material injury 也不拦（remedy 族本族词）
    hits = L10.evaluate(zh_ad, "en",
                        "The dumping causes material injury.",
                        FORBIDDEN, ALLOW)
    print("  %-4s 反倾销条目不反向拦截：%s" % ("OK" if not hits else "FAIL", hits))
    ok &= not hits

    # 4) 未入表语向：词表无该语向行 → 不误报
    hits = L10.evaluate(zh_sg, "sw", "material injury", FORBIDDEN, ALLOW)
    print("  %-4s 未入表语向不误报：%s" % ("OK" if not hits else "FAIL", hits))
    ok &= not hits

    # 5) 非贸易救济条目（other 族）→ 跳过
    hits = L10.evaluate("食品生产企业注册管理规定。", "en",
                        "material injury", FORBIDDEN, ALLOW)
    print("  %-4s 非贸易救济条目跳过：%s" % ("OK" if not hits else "FAIL", hits))
    ok &= not hits

    # 6) de 命中德语禁用形
    hits = L10.evaluate(zh_sg, "de",
                        "erhebliche materielle Schädigung der Branche.",
                        FORBIDDEN, ALLOW)
    print("  %-4s de 命中 materielle Schädigung：%s"
          % ("OK" if hits == ["materielle Schädigung"] else "FAIL", hits))
    ok &= hits == ["materielle Schädigung"]

    # 7) 法规族识别：三族分别归位
    print("  %-4s 族识别 safeguard/remedy/other：%s"
          % ("OK" if (L10.regime_of(zh_sg), L10.regime_of(zh_ad),
                      L10.regime_of("普通规定。")) ==
             ("safeguard", "remedy", "other") else "FAIL",
             (L10.regime_of(zh_sg), L10.regime_of(zh_ad),
              L10.regime_of("普通规定。"))))
    ok &= (L10.regime_of(zh_sg) == "safeguard"
           and L10.regime_of(zh_ad) == "remedy"
           and L10.regime_of("普通规定。") == "other")

    return ok


def mutate(work):
    zh = H.lang_file(work, "zh", "regulation")
    H.write_body(zh, "本条例为保障措施条例。第二条 保障措施的实施条件。")
    en = H.lang_file(work, "en", "regulation")
    H.write_body(en, "Article 2 The investigation establishes material "
                    "injury to the domestic industry.")


def main():
    direct = _direct()
    # 台架注入：保障措施母版 + en 正文 material injury 必须报红，还原归零。
    arm = H.main([("L10", mutate, "保障措施 en 误用 material injury", "regulation")])
    print("%s：%s" % (Path(sys.argv[0]).name,
                      "OK" if direct and arm == 0 else "FAIL"))
    return 0 if direct and arm == 0 else 1


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
