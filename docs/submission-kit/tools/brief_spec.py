# -*- coding: utf-8 -*-
"""派单材料生成器：母版块表 + 逐语契约词形（J-06 / I-06 回流）。

用法（仓库根执行）：
  python -u submission-kit/submit.py tools brief_spec \
      --entry submission/insights/I-06-.../ --out tmp/I-06/brief-spec

产出（全部落在 --out 下，不写 submission/、不写库）：
  block_map.md     zh 母版逐块类型/序号实测表（H2、IMG 序号写死）
  term_forms.md    命中契约的 require/forbid 词形按语展开

设计口径（FEEDBACK 2026-12-17 I-06 #1 + F-08 #3 + 2026-12-20 J-06）：
  * 唯一基准＝zh 母版；块数与 H2/IMG 序号一律实测，禁按写作计划预填。
  * 只导出与本篇母版锚点相交的契约；only_slug 不匹配的契约不下发。
  * require 词形必须原样出现在对应块；forbid 词形禁出现；forbid_re 是
    正则，只作语义避让提示，禁按字面串照抄。
  * 只读材料，不改稿、不判分、不写库；与 audit_prep 同属审前工具。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from tools import require_entry
from tools.audit_prep import fields, read_blocks
from core.textutil import _block_kind
from core.consts import LOCALES

require_entry("brief_spec")

KIT = Path(__file__).resolve().parents[1]
DB = KIT / "data" / "glossary.db"
ALL_LANGS = [l for l in LOCALES if l != "zh"]

SECTIONS = (("title", "title"), ("excerpt", "excerpt"),
            ("body", "terms"), ("refs", "refs"))
FORM_FIELDS = ("require", "require_all", "forbid", "forbid_re")


def master_of(entry: Path) -> Path:
    """从条目目录定位 zh 母版；也接受直接给出 mdx 路径。"""
    if entry.is_file() and entry.suffix == ".mdx":
        return entry
    hits = sorted(entry.glob("work/**/content/zh/*.mdx"))
    if not hits:
        raise RuntimeError("找不到 zh 母版：%s（期望 work/**/content/zh/*.mdx）" % entry)
    return hits[0]


def _slug_of(path: Path, entry: Path) -> str:
    if entry.is_file():
        return path.stem
    return path.stem


def _only_slug_match(it: dict, slug: str) -> bool:
    raw = it.get("only_slug")
    if not raw:
        return True
    vals = raw if isinstance(raw, (list, tuple)) else [raw]
    return any(str(v) == slug or str(v) in slug or slug in str(v) for v in vals)


def _as_forms(val) -> list:
    if val is None:
        return []
    if isinstance(val, str):
        return [val]
    if isinstance(val, (list, tuple)):
        return [str(x) for x in val]
    return [str(val)]


def collect_terms(spec: dict, zh_f: dict, zh_body: str, slug: str) -> dict:
    """返回 {lang: [(contract_id, section, field, [forms]), ...]}。"""
    hay = {"title": zh_f.get("title", ""), "excerpt": zh_f.get("excerpt", ""),
           "body": zh_body, "refs": zh_body}
    out = {}

    def add(lang, cid, section, field, forms):
        if not lang or not forms:
            return
        out.setdefault(str(lang), []).append(
            (str(cid), section, field, list(dict.fromkeys(forms))))

    for section, key in SECTIONS:
        for it in spec.get(key) or []:
            if not isinstance(it, dict) or not _only_slug_match(it, slug):
                continue
            anchor = str(it.get("zh") or "").strip()
            if not anchor or anchor not in hay.get(section, ""):
                continue
            cid = str(it.get("id") or "")
            for field in FORM_FIELDS:
                vals = it.get(field) or {}
                if not isinstance(vals, dict):
                    continue
                for lang, v in vals.items():
                    langs = ALL_LANGS if str(lang) == "*" else [str(lang)]
                    for lg in langs:
                        add(lg, cid, section, field, _as_forms(v))

    for it in spec.get("banned") or []:
        if not isinstance(it, dict) or not _only_slug_match(it, slug):
            continue
        anchor = str(it.get("zh") or "").strip()
        if anchor and anchor not in zh_body:
            continue
        add(it.get("lang"), str(it.get("id") or ""), "banned",
            "forbid", _as_forms(it.get("terms")))

    for lang in out:
        out[lang].sort(key=lambda r: (r[0], r[1], r[2]))
    return out


def block_map(path: Path, slug: str) -> tuple:
    head, _src, blocks = read_blocks(path)
    zh_f = fields(head)
    zh_body = "\n\n".join(blocks)
    lines = [
        "# %s 母版块表（实测，派单任务书逐块写死）" % slug,
        "",
        "- 母版：`%s`" % path,
        "- 总块数：**%d**（任务书禁按写作计划预填；以本表为准）" % len(blocks),
        "- 规则：译语块数、块序、H2/IMG 序号必须与本表一一对应。",
        "",
        "| 块 | 类型 | 首行（截断 60 字） |",
        "| --- | --- | --- |",
    ]
    h2, img = [], []
    for i, b in enumerate(blocks, 1):
        kind = _block_kind(b)
        if kind == "H2":
            h2.append(i)
        if kind == "IMG":
            img.append(i)
        one = b.splitlines()[0].replace("|", "\\|")[:60]
        lines.append("| b%02d | %s | %s |" % (i, kind, one))
    lines.insert(6, "- H2 序号：%s" % (", ".join("b%02d" % i for i in h2) or "无"))
    lines.insert(7, "- IMG 序号：%s" % (", ".join("b%02d" % i for i in img) or "无"))
    lines.insert(8, "")
    return "\n".join(lines) + "\n", zh_f, zh_body, len(blocks), h2, img


def term_forms(terms: dict, slug: str) -> str:
    lines = [
        "# %s 派单词形（按母版锚点命中的契约真值）" % slug,
        "",
        "- `require` / `require_all`：对应块**原样照抄**，不得按本语习惯改写或省略。",
        "- `forbid`：禁出现；`forbid_re` 是正则，只作语义避让提示，禁当字面串照抄。",
        "- 连写/分写差异（如 bn `ভোগ কর`）按本表原样落稿。",
        "",
    ]
    if not terms:
        lines.append("（本篇母版未命中带语向词形的契约）\n")
        return "\n".join(lines)
    for lang in sorted(terms):
        lines += ["## %s" % lang, ""]
        for cid, section, field, forms in terms[lang]:
            lines.append("- %s（%s／%s）：%s" %
                         (cid, section, field, " / ".join(forms)))
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="派单材料：母版块表 + 逐语契约词形")
    ap.add_argument("--entry", required=True, help="条目目录或 zh 母版 mdx 路径")
    ap.add_argument("--out", help="输出目录（默认 tmp/brief-spec/<slug>）")
    ap.add_argument("--json", action="store_true", help="机器可读摘要")
    args = ap.parse_args()

    entry = Path(args.entry)
    if not entry.exists():
        print("--entry 不存在：%s" % entry, file=sys.stderr)
        return 2
    path = master_of(entry)
    slug = _slug_of(path, entry)
    out = Path(args.out) if args.out else Path("tmp") / "brief-spec" / slug
    out.mkdir(parents=True, exist_ok=True)

    bmap, zh_f, zh_body, n, h2, img = block_map(path, slug)
    (out / "block_map.md").write_text(bmap, encoding="utf-8", newline="\n")

    try:
        from core import db
        spec = db.policy_spec(db.load_policy(str(DB)))
    except Exception as exc:
        print("策略库不可用，词形表为空：%s" % exc, file=sys.stderr)
        spec = {}
    terms = collect_terms(spec, zh_f, zh_body, slug)
    (out / "term_forms.md").write_text(term_forms(terms, slug),
                                      encoding="utf-8", newline="\n")

    summary = {"result": "ok", "slug": slug, "master": str(path),
               "blocks": n, "h2": h2, "img": img,
               "contract_langs": len(terms), "out": str(out)}
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print("块数 %d（H2 %d、IMG %d）｜契约语向 %d｜产出 %s"
              % (n, len(h2), len(img), len(terms), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
