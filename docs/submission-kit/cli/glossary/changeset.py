# -*- coding: utf-8 -*-
"""glossary 主题模块（第二批入口拆分；分支体逐字迁自 submit.py）。"""
import argparse
import datetime
import glob
import io
import json
import os
import re
import shutil
import sys
import time

from core import db, loader                             # noqa: E402
from core import rule_registry                           # noqa: E402
from core.model import Context, Finding                  # noqa: E402
from core.consts import CORE_RULES, LOCALES, RULE_META, SLUG_RE     # noqa: E402
from core import kit_hygiene                            # noqa: E402
from core.checker import (
    purge_entry_extras, resolve_check_root,
)                                                       # noqa: E402
from core import checker as _checker                     # noqa: E402
from core.checker import _run_batch                      # noqa: E402
from core import contract_health                        # noqa: E402
from core import arch_health                            # noqa: E402
from core import deps                                    # noqa: E402
from core import tmp_root as _tmp_root                   # noqa: E402
from plugins._style import check_style                   # noqa: E402

from cli.common import (DB_PATH, KIT, _die, _hygiene,
                        _plugins, _policy, _rel,
                        _report_skipped,
                        _strip_entry_tmp)  # noqa: F401
from cli.glossary.lexicon import (  # noqa: F401
    _LANG_KEY_RX, _LEXICON_COL_NOTES, _LEXICON_GATE_LIDS,
    _lexicon_corpus_probe)

def _act_list(args, action, conn_kw, policy, doc_path, payload_file):
    rows = [c for c in policy.contracts
            if (not args.section or c["section"] == args.section)]
    out = []
    for c in rows:
        fs = [f for f in policy.forms if f["term_id"] == c["id"]]
        if args.lang and args.lang not in {f["lang"] for f in fs} \
                and "*" not in {f["lang"] for f in fs}:
            continue
        out.append({"id": c["id"], "section": c["section"],
                    "zh": c["zh_anchor"], "scope": c["scope"],
                    "count": c["count"], "revision": c["revision"],
                    "forms": len(fs), "note": (c["note"] or "")[:80]})
    if args.json:
        print(json.dumps({"count": len(out), "contracts": out},
                         ensure_ascii=False, indent=2))
    else:
        for r in out:
            print("%-8s %-52s zh=%-20s rev=%d forms=%d"
                  % (r["section"], r["id"], (r["zh"] or "")[:18],
                     r["revision"], r["forms"]))
        print("共 %d 条" % len(out))
    return 0

def _act_get(args, action, conn_kw, policy, doc_path, payload_file):
    rows = [c for c in policy.contracts
            if c["id"] == args.cid or c["orig_id"] == args.cid]
    if not rows:
        return _die("未找到契约：%s" % args.cid, 3)
    if args.json:
        print(json.dumps([{"id": c["id"], "section": c["section"],
                           "revision": c["revision"],
                           "payload": c["payload"]}
                          for c in rows], ensure_ascii=False, indent=2))
    else:
        for c in rows:
            print(json.dumps(c["payload"],
                             ensure_ascii=False, indent=2))
    return 0

def _act_add_update(args, action, conn_kw, policy, doc_path, payload_file):
    try:
        if args.payload:
            payload = json.loads(args.payload)
        elif payload_file:
            with open(payload_file, encoding="utf-8") as fh:
                payload = json.load(fh)
        else:
            return _die("需要 --payload=<json> / --payload-file=<文件> "
                        "或直接给 JSON 文件路径", 3)
        dry = bool(getattr(args, "dry_run", False))
        r = db.glossary_write(conn_kw["db_path"], action, args.section,
                              payload=payload,
                              base_revision=args.base_revision,
                              dry_run=dry)
        print(json.dumps({"result": "ok", "dryRun": dry, "change": r,
                          "policy_version": db.load_policy(
                              conn_kw["db_path"]).policy_version},
                         ensure_ascii=False, indent=2))
        return 0
    except db.ConflictError as exc:
        return _die("并发冲突：%s" % exc, 3)
    except Exception as exc:
        return _die("写入失败：%s" % exc, 2)

def _act_delete(args, action, conn_kw, policy, doc_path, payload_file):
    try:
        dry = bool(getattr(args, "dry_run", False))
        r = db.glossary_write(conn_kw["db_path"], "delete", args.section,
                              cid=args.cid,
                              base_revision=args.base_revision,
                              dry_run=dry)
        print(json.dumps({"result": "ok", "dryRun": dry, "change": r},
                         ensure_ascii=False))
        return 0
    except db.ConflictError as exc:
        return _die("并发冲突：%s" % exc, 3)

def _act_export(args, action, conn_kw, policy, doc_path, payload_file):
    cs = db.build_changeset(conn_kw["db_path"],
                            since_revision=args.since_revision,
                            against=args.against,
                            db_label="submit-v%d" % policy.policy_version)
    txt = json.dumps(cs, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(txt + "\n")
        print("written %s（%d ops，cs_id %s）"
              % (args.out, len(cs["ops"]), cs["cs_id"][:16]))
    else:
        print(txt)
    return 0

def _act_import(args, action, conn_kw, policy, doc_path, payload_file):
    if not doc_path:
        return _die("import 需要 changeset JSON 文件路径", 3)
    try:
        with open(doc_path, encoding="utf-8") as fh:
            cs = json.load(fh)
    except (OSError, ValueError) as exc:
        return _die("changeset 文件无法读取：%s" % exc, 2)
    try:
        applied, skipped, conflicts = db.import_changeset(
            conn_kw["db_path"], cs, dry_run=args.dry_run,
            force=args.force)
    except db.PolicyError as exc:
        return _die("changeset 基线不兼容：%s" % exc, 3)
    if conflicts:
        print(json.dumps({"result": "CONFLICT", "conflicts": conflicts},
                         ensure_ascii=False, indent=2))
        return 3
    print(json.dumps({"result": "ok", "applied": applied,
                      "skipped": skipped, "dryRun": args.dry_run},
                     ensure_ascii=False))
    return 0

def _act_diff(args, action, conn_kw, policy, doc_path, payload_file):
    sys.stdout.write(db.diff_markdown(
        conn_kw["db_path"], against=args.against,
        since_revision=args.since_revision))
    return 0

def _act_resolve(args, action, conn_kw, policy, doc_path, payload_file):
    if not doc_path:
        return _die("resolve 需要 changeset JSON 文件路径", 3)
    try:
        with open(doc_path, encoding="utf-8") as fh:
            cs = json.load(fh)
    except (OSError, ValueError) as exc:
        return _die("changeset 文件无法读取：%s" % exc, 2)
    if args.theirs:
        cs = dict(cs)
        cs["ops"] = [dict(op, base_revision=None) for op in cs["ops"]]
        cs.pop("cs_id", None)
        cs["cs_id"] = db._cs_id({k: v for k, v in cs.items()
                                 if k != "cs_id"})
        out = args.out or doc_path + ".resolved.json"
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(cs, fh, ensure_ascii=False, indent=2)
        cs["force_resolved"] = True
        applied, skipped, conflicts = db.import_changeset(
            conn_kw["db_path"], cs, dry_run=False, force=True)
        print(json.dumps({"result": "ok", "strategy": "theirs",
                          "changeset": out, "applied": applied},
                         ensure_ascii=False))
        return 0
    if args.ours:
        print(json.dumps({"result": "ok", "strategy": "ours",
                          "applied": 0,
                          "note": "已放弃来方全部 ops，主线保持不变"},
                         ensure_ascii=False))
        return 0
    return _die("resolve 需 --ours 或 --theirs", 3)
