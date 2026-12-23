# -*- coding: utf-8 -*-
"""自检：P125 —— 单块增写偏厚；短母版块（落款/日期）不参与比例判定（v1.2 REG427）"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    _c = _up / "submission-kit" / "selftest" / "_harness.py"
    if _c.exists():
        sys.path.insert(0, str(_c.parent))
        break
import _harness as H                                     # noqa: E402

NAME = "parity-block-expansion.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def _load(tag):
    sp = importlib.util.spec_from_file_location(tag, str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _emit_collector(bucket):
    def emit(rule, sev, loc, msg):
        bucket.append((loc, msg))
    return emit


def mutate(work):
    zh = H.lang_file(work, "zh", kind="regulation")
    fr = H.lang_file(work, "fr", kind="regulation")

    def _vis(s):
        return len("".join(s.split()))

    mb = [b.strip() for b in H.body_of(zh).strip().split("\n\n") if b.strip()]
    blocks = [b.strip() for b in H.body_of(fr).strip().split("\n\n") if b.strip()]
    idx = next((i for i, b in enumerate(blocks)
                if i and i < len(mb) and 40 <= len(b) <= 400
                and _vis(mb[i]) >= 25 and "<!-- original -->" not in b), None)
    if idx is None:
        raise RuntimeError("find no block to expand")
    blocks[idx] = " ".join([blocks[idx]] * 5)
    H.write_body(fr, "\n\n" + "\n\n".join(blocks) + "\n")


MASTER = [
    "\u5e02\u573a\u76d1\u7763\u603b\u5c40\u3000\u5de5\u4e1a\u548c\u4fe1\u606f\u5316\u90e8",
    "\u672c\u516c\u544a\u81ea\u53d1\u5e03\u4e4b\u65e5\u8d77\u5bf9\u7535\u5668\u7535\u5b50"
    "\u4ea7\u54c1\u6709\u5bb3\u7269\u8d28\u9650\u7528\u5408\u683c\u8bc4\u5b9a\u6d3b\u52a8"
    "\u5b9e\u884c\u8fc7\u6e21\u5b89\u6392\u3002",
    "\u81ea\u4e8c\u3007\u4e8c\u4e03\u5e74\u516b\u6708\u4e00\u65e5\u8d77\uff0c\u76f8\u5173"
    "\u4ea7\u54c1\u5e94\u5f53\u4f9d\u636e\u65b0\u7684\u9650\u91cf\u8981\u6c42\u6807\u51c6"
    "\u5f00\u5c55\u5408\u683c\u8bc4\u5b9a\uff0c\u539f\u6807\u51c6\u4e0d\u518d\u4f5c\u4e3a"
    "\u5408\u683c\u8bc4\u5b9a\u4f9d\u636e\u3002",
    "\u5404\u6709\u5173\u68c0\u9a8c\u68c0\u6d4b\u673a\u6784\u5e94\u5f53\u505a\u597d\u6807"
    "\u51c6\u8f6c\u6362\u7684\u6280\u672f\u51c6\u5907\uff0c\u786e\u4fdd\u8fc7\u6e21\u671f"
    "\u5185\u5408\u683c\u8bc4\u5b9a\u5de5\u4f5c\u5e73\u7a33\u6709\u5e8f\u3002",
]
FR = [
    "Administration generale de la reglementation des marches "
    "Ministere de l'Industrie et des Technologies de l'information",
    "Le present avis prevoit un regime transitoire pour l'evaluation de la "
    "conformite des substances dangereuses.",
    ("A compter du 1er aout 2027, les produits concernes doivent etre evalues "
     "selon la nouvelle norme limite, l'ancienne norme cessant de servir de base. ") * 4,
    "Les organismes d'inspection doivent preparer la conversion des normes "
    "pour garantir la continuite des travaux.",
]


class _Art(object):
    parity_on = True
    master_lang = "zh"
    slug = "unit-p125"

    def __init__(self):
        self.parsed = {"fr": "\n\n".join(FR)}
        self.langs = ["zh", "fr"]

    def blocks(self, lg):
        return MASTER if lg == "zh" else FR

    def body(self, lg):
        return "\n\n".join(self.blocks(lg))


class _View(object):
    articles = [_Art()]


def unit_main():
    m = _load("p125_draft")
    hits = []
    m.run(_View(), _emit_collector(hits))
    hits = [(l, d) for l, d in hits if l.startswith("fr/")]
    if len(hits) != 1:
        raise SystemExit("P125 unit: expect exactly 1 hit (block 3), got %r" % (hits,))
    msg = hits[0][1]
    if "\u7b2c3\u5757" not in msg and "3" not in msg:
        raise SystemExit("P125 unit: hit not on block 3: %s" % msg)
    if "\u7b2c1\u5757" in msg:
        raise SystemExit("P125 unit: short master block 1 must be exempt: %s" % msg)
    print("  P125 unit PASS (short-master block exempt + long block still hit)")
    return 0


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P125", mutate, "fr single block expanded 3x", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
