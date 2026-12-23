# -*- coding: utf-8 -*-
"""自检：R28 —— 法规 excerpt 须为单句（序数点 / 缩写点豁免）

说明：官方样例 template/regulation 的 ja/ko 摘录本就是两句形状，管线基线不为
本条判红，故本臂以纯函数直测为主：多句堆叠必须判红，单句（含序数点、缩写点）
必须放行。
v6（REG401 回流）：be/ru `г.`、uk `р.` 与 v4 pl `r.` / v2 bg `г.` 同形同义，
补齐后放行；真多句仍报。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "frontmatter-reg-excerpt-single-sentence.py"
# 加载兼容两种落点（P143 教训）：
#   草稿树 tmp/rule-draft/<d>/selftest/ —— 祖先里找 <root>/submission-kit/plugins
#   kit 正式位 submission-kit/selftest/ —— 祖先 submission-kit 自身即 kit 根
_KIT = None
for _p in _HERE.parents:
    if (_p / "core").exists() and (_p / "plugins").exists():
        _KIT = _p                       # 臂已在 kit 内
        break
    if (_p / "submission-kit" / "core").exists():
        _KIT = _p / "submission-kit"    # 臂在草稿树
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "frontmatter-reg-excerpt-single-sentence.py"
                                          if _KIT else None)
sys.path.insert(0, str(_KIT) if _KIT else str(_HERE.parents[1]))
_spec = importlib.util.spec_from_file_location("r28", str(_PLUGIN))
R28 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R28)


def _direct():
    ok = True
    # (摘要, 是否含多余句末标点, 语向)
    cases = [
        # 单句：含 fi/hr/sr 日期序数点与 br./No. 缩写点，均应豁免
        ("Asetus 284, voimassa 1. joulukuuta 2026, siirtää tarkastuksen määränpäähän.", False, "fi"),
        ("Uredba br. 284 od 1. prosinca 2026 prenosi uvoznu kontrolu.", False, "hr"),
        ("Уредба № 284 од 1. децембра 2026 преноси контролу.", False, "sr"),
        ("Decree No. 284, effective 1 December 2026, moves inspection to the destination.", False, "en"),
        # v2（REG298）：本语题录缩写点豁免，按 lang 生效
        ("Съобщение № 126 от 2021 г. изисква персонал.", False, "bg"),
        ("Anuncio n.º 126 de 2021 de la NMPA: una sola frase.", False, "es"),
        ("Oznámení č. 126/2021: jedna věta.", False, "cs"),
        ("Obvestilo št. 126/2021: en stavek.", False, "sl"),
        ("Обавештење бр. 126/2021: једна реченица.", False, "sr"),
        ("Tangazo la NMPA Na. 126/2021: sentensi moja.", False, "sw"),
        ("NMPA सूचना नं. 126/2021: एक वाक्य।", False, "ne"),
        # v5（REG418）：es `núm.` 与 ca `núm.` 同形，REG298 漏收 es，补齐后须放行
        ("Anuncio 2026 núm. 171 levanta la prohibición según el análisis de riesgos.", False, "es"),
        ("Anunci 2026 núm. 171 aixeca la prohibició segons l'anàlisi de riscos.", False, "ca"),
        # v7（REG422）：de 日期序数点+大写月份名+年份是合法单句，须放行
        ("Ab 1. Oktober 2022 gibt es elektronische Zertifikate, bei Änderungen ist das Papierzertifikat zurückzugeben.", False, "de"),
        ("Ab dem 23. Oktober 2026 registrieren sich Ausführer nach China.", False, "de"),
        # v7 负向：真「数字点+大写句首（非月份+年份）」仍是多句，防放宽吞句末
        ("Die Regel gilt ab 1. Januar. Eine zweite Regel folgt separat.", True, "de"),
        ("Verordnung Nr. 75. Forbuddet gælder hele landet.", True, "da"),
        # v6（REG401）：be/ru `г.`、uk `р.`「年」缩写与 v4 pl `r.` 同族，补齐后放行
        ("З 1 снежня 2026 г. уводзіцца рэгістрацыя замежных вытворцаў.", False, "be"),
        ("С 1 декабря 2026 г. вводится регистрация иностранных производителей.", False, "ru"),
        ("З 1 грудня 2026 р. запроваджується реєстрація іноземних виробників.", False, "uk"),
        # v3（REG301 hy）：U+2024 单点引导符也是句读，内部出现即多句
        ("Մեկ նախադասություն։", False, "hy"),
        ("Առաջին մասը․ երկրորդ մասը.", True, "hy"),
        # 两句堆叠：除结尾外还有一个句末标点
        ("Uredba br. 284 od 1. prosinca 2026 prenosi kontrolu. Drugi opis odredbi.", True, "hr"),
        ("第一条规定明确检验地点。第二条明确样品免检安排。", True, "zh"),
        # 负向：es 补 `núm` 只豁免缩写点，真多句仍须报红（防全球放宽吞句末）
        ("Anuncio núm. 171 levanta la prohibición. Una segunda frase aparece.", True, "es"),
        # 本语缩写表不得全球放宽：en 的 n. 不是缩写，仍是多句
        ("Notice n. 126 applies. A second sentence follows.", True, "en"),
        # 负向：be/ru/uk 的 г./р. 豁免只限缩写点，真多句仍须报红
        ("Рэгістрацыя пачынаецца 1 снежня 2026 г. Другая фраза тлумачыць парадак.", True, "be"),
        ("Регистрация начинается 1 декабря 2026 г. Вторая фраза объясняет порядок.", True, "ru"),
        ("Реєстрація починається 1 грудня 2026 р. Друга фраза пояснює порядок.", True, "uk"),
    ]
    for excerpt, want_bad, lang in cases:
        bad = bool(R28.extra_sentence_marks(excerpt, lang))
        good = bad == want_bad
        print("  %-4s [%s] %-58s multi=%s want=%s"
              % ("OK" if good else "FAIL", lang, excerpt[:58], bad, want_bad))
        ok &= good

    # v8: emit 文案须给「用逗号/连接词合成一句」示例
    class _Art:
        is_reg = True
        slug = "unit"

        def __init__(self):
            self.parsed = {"zh", "de"}
            self._fm = {"de": {"excerpt": "Die Regel gilt ab 2026. Sie betrifft alle Betriebe."}}

        def fm(self, lang):
            return self._fm.get(lang, {})

    class _View:
        articles = [_Art()]

    out = []
    R28.run(_View(), lambda rule, sev, where, detail: out.append((rule, sev, detail)))
    txt = " || ".join(x[2] for x in out if x[0] == "R28")
    hint_ok = "逗号" in txt and "连接词" in txt
    print("  %-4s emit 给合成一句示例：%s" % ("OK" if hint_ok else "FAIL", txt[:160]))
    ok &= hint_ok
    return ok


def main():
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if _direct() else "FAIL"))
    return 0 if _direct() else 1


if __name__ == "__main__":
    sys.exit(main())
