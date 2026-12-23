# -*- coding: utf-8 -*-
"""自检：P114 —— 相邻重复短语（2–3 词整段复制）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _plugin():
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "repph", Path(H.KIT) / "plugins" / "text-repeat-phrase.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check_scope():
    """判据射程断言：真复制须抓、习语与单相邻词须放行。

    台架 red 模式表达不了「该形状不报」；这里直接调插件 `_phrases` 做对照。
    """
    mod = _plugin()
    ok = True
    cases = [
        # 真复制：两词术语整段复制（REG319 vi 实证 24 处）
        ("Đơn xin bằng sáng chế sáng chế phải được nộp.", True),
        # 三词整段复制
        ("Nộp hồ sơ hồ sơ hồ sơ tại cơ quan.", True),
        # 西语合法句法：de la de la anterior（依赖前一项的）→ 放行
        ("dependa de la de la anterior invención.", False),
        # 斯瓦希里重叠习语：moja kwa moja（直接）→ 放行
        ("bidhaa iliyopatikana moja kwa moja kwa njia hiyo.", False),
        # 逐格习语：riga per riga / punct cu punct → 放行
        ("citirea se face riga per riga per coloană.", False),
        ("se citește punct cu punct cu atenție.", False),
        # 单相邻词重复属 P10 射程，P114 不抢
        ("Please check the the form before filing.", False),
        # 句界重复（中间有标点）不属复制
        ("Jedna prijava patenta. Jedna prijava mora sadržavati.", False),
        # REG370 回流：vi「Nhà đầu tư đầu tư vào…」主体名尾段 + 谓语确实会被
        # `_phrases` 检出（跨词同形），放行由白名单层负责，见下函数
        ("Nhà đầu tư đầu tư vào khoản đầu tư ra nước ngoài.", True),
    ]
    for text, want in cases:
        got = bool(mod._phrases(text))
        if got != want:
            print("FAIL P114 射程断言: %r 期望 %s 实得 %s" % (text, want, got))
            ok = False
    return ok


def _check_whitelist_layer():
    """白名单过滤层断言：REG370 的 vi 跨词同形放行、真复制仍抓。

    台架 red 模式表达不了「该形状放行」；`_phrases` 只负责检出，白名单在
    `run` 里生效，故这里直接调插件 `_whitelisted` 做对照断言。
    """
    mod = _plugin()
    ok = (mod._whitelisted("vi", "đầu tư đầu tư")
          and not mod._whitelisted("vi", "hồ sơ hồ sơ")
          and not mod._whitelisted("en", "the the")
          and not mod._whitelisted("vi", "đầu tư lại đầu tư lại"))
    return ok


def mutate_vi_phrase_repeat(work):
    p = H.lang_file(work, "vi")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nĐơn xin bằng sáng chế sáng chế phải được nộp cho cơ quan.\n")


def mutate_es_phrase_repeat(work):
    p = H.lang_file(work, "es")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nEl examen técnico examen técnico debe realizarse ante el órgano.\n")


if __name__ == "__main__":
    if not _check_scope():
        raise SystemExit(1)
    if not _check_whitelist_layer():
        print("FAIL P114 白名单过滤层断言失败")
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P114", mutate_vi_phrase_repeat, "vi 出现 bằng sáng chế sáng chế"),
        ("P114", mutate_es_phrase_repeat, "es 出现 examen técnico examen técnico"),
    ]))
