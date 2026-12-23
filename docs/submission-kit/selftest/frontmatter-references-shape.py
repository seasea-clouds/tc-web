# -*- coding: utf-8 -*-
"""自检：F08 —— reference 用 http 链接
v1.16：注入臂（官方尺 gov.cn http → warning 报点）；单元臂三向断言
（gov.cn http=warning／非 gov.cn http=error／https=0）。"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "frontmatter-references-shape.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "frontmatter-references-shape.py").exists():
        _KIT = _up / "submission-kit"
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (
    _KIT / "plugins" / "frontmatter-references-shape.py" if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "fr")
    s = p.read_text(encoding="utf-8")
    p.write_text(s.replace("https://", "http://", 1),
                 encoding="utf-8", newline="\n")


def _load():
    sp = importlib.util.spec_from_file_location("f08_arm_plugin", str(_PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class _Art:
    slug = "unit-f08"

    def __init__(self, refs, langs=("fr",)):
        self._refs = refs
        self._langs = list(langs)

    @property
    def langs(self):
        return self._langs

    def fm(self, lg):
        return {"references": self._refs}


class _ArtByLang:
    """多语各自 references 的桩（v1.17 聚合断言用）。"""
    slug = "unit-f08-multi"

    def __init__(self, by_lang):
        self._by_lang = by_lang
        self.langs = list(by_lang)

    def fm(self, lg):
        return {"references": self._by_lang[lg]}


def unit_main():
    m = _load()

    def run_refs(refs):
        out = []

        def emit(rule, sev, loc, msg):
            out.append(sev)

        m.run(type("V", (), {"articles": [_Art(refs)]})(), emit)
        return out

    cases = [
        # gov.cn 系 http → warning（不阻断）
        ([{"title": "GB 10136", "url": "http://jckspj.customs.gov.cn/pdf/x.pdf"}],
         ["warning"], "gov.cn http 降 warning"),
        # 非 gov.cn http → error
        ([{"title": "Blog", "url": "http://example.com/a"}],
         ["error"], "非 gov.cn http 照报 error"),
        # https → 0
        ([{"title": "OK", "url": "https://www.gov.cn/a.htm"}],
         [], "https 不报"),
        # 裸串 → error
        ([{"title": "Bare", "url": "ftp://files.example.com/x"}],
         ["error"], "非 http/https 形照报 error"),
    ]
    for refs, exp, desc in cases:
        got = run_refs(refs)
        if got != exp:
            raise SystemExit("F08 单元臂 %s：exp=%s got=%s"
                             % (desc, exp, got))
        print("  F08 单元臂 OK %s" % desc)

    # v1.17 聚合臂：三语共用同一 gov.cn http URL → 只报 1 条 warning，loc=slug
    multi = _ArtByLang({
        "fr": [{"title": "A", "url": "http://www.customs.gov.cn/a.html"}],
        "de": [{"title": "A", "url": "http://www.customs.gov.cn/a.html"}],
        "es": [{"title": "A", "url": "http://www.customs.gov.cn/a.html"}],
    })
    out = []

    def emit2(rule, sev, loc, msg):
        out.append((sev, loc, msg))

    m.run(type("V", (), {"articles": [multi]})(), emit2)
    if len(out) != 1 or out[0][0] != "warning" or "/" in out[0][1]:
        raise SystemExit("F08 v1.17 聚合臂：三语同 URL 应聚合为 1 条 warning "
                         "且 loc=slug，got=%r" % (out,))
    if "3 语" not in out[0][2]:
        raise SystemExit("F08 v1.17 聚合臂：文案应标出复用语数，got=%r" % (out[0],))
    print("  F08 单元臂 OK v1.17 三语同 URL 聚合为 1 条 warning")
    print("F08 单元臂 PASS（gov.cn 降档三向 + 聚合臂）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("F08", mutate, "fr references 的 https 改成 http")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
