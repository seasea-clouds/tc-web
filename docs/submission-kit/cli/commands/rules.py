# -*- coding: utf-8 -*-
"""CLI 命令模块（第二批入口拆分，代码逐字迁自 submit.py）。"""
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

from core import db, loader, model                       # noqa: E402
from core import rule_registry                          # noqa: E402
from core.arch_health import shared_purity_problems     # noqa: E402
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

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 rules 块）。"""
    r = sub.add_parser(
        "rules",
        help="【治理】规则一览与受控变更：list / diff / adopt / import / delete")
    common(r)
    r.add_argument("action", nargs="?", default="list",
                   choices=["list", "diff", "adopt", "import", "delete"])
    r.add_argument("rule_id", nargs="?",
                   help="delete：规则号，如 P75")
    r.add_argument("--plugin", metavar="PATH",
                   help="import：插件草稿路径（必须在工具包之外的临时目录）")
    r.add_argument("--selftest", metavar="PATH",
                   help="import：自检臂草稿路径（必须与插件同名、成对导入）")
    r.add_argument("--force", action="store_true",
                   help="import：允许覆盖同名插件或迁移规则归属")
    r.add_argument("--yes", action="store_true",
                   help="import / delete / adopt：确认写盘")
    r.add_argument("--verbose", action="store_true")


def _rule_summary(plugin, rule):
    """规则短摘要：RULE_META 未收录时回退插件模块 docstring 首行。

    M3 插件化后 RULE_META 只剩 22 条（core 级与少数早期规则），`rules`
    表对 156/175 条规则曾显示空摘要——而兜底
    `rule_catalog().get(r, "")` 取的是状态字典（count/registered/meta），
    永远拿不到说明，等于没有兜底。每个插件 docstring 首行本就是
    「规则号：一句话口径」，直接取用即可 175/175 有摘要，不再维护第二份清单。
    """
    doc = getattr(plugin.get("module"), "__doc__", "") or ""
    first = doc.strip().splitlines()[0].strip() if doc.strip() else ""
    if not first:
        return ""
    for sep in ("：", ":"):
        if first.startswith(rule + sep):
            return first[len(rule) + 1:].strip()
    return first


def _atomic_write(path, text):
    """同目录 tmp + replace：写一半的文件不会被下一个入口读到。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _refresh_registry_state():
    """注册表落盘后刷新进程内已知规则集合（经 model 单点注入）。

    第五批 5a 取代 importlib.reload(core.consts)：loader 声明校验、
    Finding 规则校验、glossary_loader 契约校验统一走 model.get_known_rules()
    （注入态优先、回落 consts 快照）。reload 只刷新模块属性，覆盖不到
    from-import 绑定，且会重建 consts 模块对象——已废弃。
    """
    data, _err = rule_registry.try_load(KIT)
    if data is not None:
        model.set_known_rules(rule_registry.known_rules_of(data))


def _policy_bump_and_sync():
    """规则变更后：policy_version +1。插件真源是 rules_registry.json。"""
    con = db.connect(DB_PATH)
    try:
        db._bump(con)
        con.commit()
    finally:
        con.close()
    plugins, _skipped = loader.discover(KIT)
    return len(plugins)


def _rules_list(args):
    plugins, _ = _plugins()
    data, err = rule_registry.try_load(KIT)
    meta = rule_registry.rules_of(data) if data else dict(RULE_META)
    rows = []
    for p in plugins:
        for r in p["rules"]:
            sev, desc = meta.get(r, ("error", ""))
            if not desc:
                desc = _rule_summary(p, r)
            rows.append({"rule": r, "plugin": p["id"], "phase": p["phase"],
                         "severity": sev, "enabled": p["enabled"],
                         "summary": desc,
                         "rationale": p["rationale"].get(r) if args.verbose
                         else None})
    # CORE_RULES（C01/H01/H02）由 core 发射、没有 plugins/ 文件，但仍要在
    # 规则表里出现——`rules` 是查规则的唯一入口。
    for r in sorted(CORE_RULES):
        sev, desc = meta.get(r, ("error", ""))
        rows.append({"rule": r, "plugin": "(core)", "phase": 0,
                     "severity": sev, "enabled": True,
                     "summary": desc or "core 级规则",
                     "rationale": ("core 级守卫：由 core/checker.py 的包级守卫与 "
                                   "core/kit_hygiene.py 发射，结构上不写成 "
                                   "plugins/ 下的一规则一文件"
                                   if args.verbose else None)})
    rows.sort(key=lambda x: x["rule"])
    if args.json:
        print(json.dumps({"count": len(rows), "rules": rows,
                          "registry_error": err or None},
                         ensure_ascii=False, indent=2))
    else:
        if err:
            print("[警告] %s（当前视图不完整）" % err)
        for r in rows:
            print("%-6s %-22s %-8s %s" % (r["rule"], r["plugin"],
                                           r["severity"], r["summary"][:70]))
            if args.verbose and r["rationale"]:
                print("       " + r["rationale"][:300].replace("\n", " "))
    return 0


def _rules_diff(args):
    """注册表 vs 磁盘：只报不改，用于「改完判据、还没走入口」的事后核对。"""
    data, err = rule_registry.try_load(KIT)
    if data is None:
        return _die("规则注册表不可用：%s（先跑 rules adopt --yes）" % err, 2)
    diff = rule_registry.audit(KIT, data)
    bad = {k: v for k, v in diff.items() if isinstance(v, list) and v}
    labels = (("unregistered", "未登记插件"),
              ("missing", "登记了但磁盘缺"),
              ("hash_mismatch", "插件指纹不一致"),
              ("selftest_unregistered", "自检臂未登记"),
              ("selftest_missing", "自检臂缺失"),
              ("selftest_hash_mismatch", "自检臂指纹不一致"),
              ("orphan_rule", "无插件指向的规则"))
    if args.json:
        print(json.dumps({"ok": not bad, "diff": diff}, ensure_ascii=False,
                         indent=2))
    elif not bad:
        print("规则注册表与磁盘一致（%d 插件 / %d 规则）"
              % (len(data["plugins"]), len(data["rules"])))
    else:
        for key, label in labels:
            if diff.get(key):
                print("%-16s %s" % (label, ", ".join(diff[key][:10])))
        print("\n修复：合法变更走 `submit.py rules import|delete`；"
              "首次登记或灾后重建走 `rules adopt --yes`。")
    return 0 if not bad else 2


def _rules_adopt(args):
    """按磁盘现状重写注册表（**只允许注册表缺失/损坏时**：首次迁移 / 灾后重建）。

    注册表正常时禁止 adopt：它会把 `plugins/` 下任意手写插件直接登记为合法，
    绕过 `rules import` 的静态校验、自检臂实跑与 policy bump——白名单等于失效。
    合法新增一律走 `rules import`；判据改动走 `import --force` 或 `delete`。
    """
    cur, err = rule_registry.try_load(KIT)
    if cur is not None:
        diff = rule_registry.audit(KIT, cur)
        bad = [x for x in (diff.get("unregistered") or [])
               if not os.path.basename(str(x)).startswith("_")]
        if bad:
            return _die(
                "注册表存在，但有 %d 个插件未登记：%s\n"
                "  合法新增只能走 `rules import --plugin … --selftest … --yes`"
                "（入口做静态校验 + 自检臂实跑）；"
                "adopt 只用于注册表缺失/损坏后的重建。"
                % (len(bad), ", ".join(bad[:5])), 3)
        # 未登记的下划线文件（新共享模块）：import 无法登记它（没有臂），
        # adopt 是唯一入册路径——但必须先过共享层纯度检查（A9：不夹带
        # 契约常量 / run·review / emit），否则「手写 _*.py → adopt 洗白」
        # 的口子重新敞开。4d（2026-12-07）随 A9 扩展加入。
        new_shared = [x for x in (diff.get("unregistered") or [])
                      if os.path.basename(str(x)).startswith("_")]
        if new_shared:
            import ast as _ast
            purity = []
            for nm in new_shared:
                p = os.path.join(KIT, "plugins", nm)
                try:
                    with io.open(p, encoding="utf-8") as fh:
                        tree = _ast.parse(fh.read())
                except Exception:
                    purity.append("%s: 语法不可解析" % nm)
                    continue
                probs = shared_purity_problems(tree)
                if probs:
                    purity.append("%s: %s" % (nm, " / ".join(probs)))
            if purity:
                return _die(
                    "未登记共享模块未通过 A9 纯度检查：%s\n"
                    "  共享层不得夹带判据（契约常量 / run·review 定义 / emit 调用）。"
                    % purity, 3)
        drift = ((diff.get("hash_mismatch") or [])
                 + (diff.get("missing") or [])
                 + (diff.get("selftest_hash_mismatch") or []))
        # 共享层（plugins/_*.py）是 SEALED 框架代码：维护者改后由重签把关，
        # 不因它阻止 adopt，但需要重建来同步 shared 指纹；判据插件的差异
        # 仍然拒绝（防「手写插件 → adopt 洗白」）。
        shared_drift = [x for x in drift
                        if os.path.basename(str(x)).startswith("_")]
        drift = [x for x in drift
                 if not os.path.basename(str(x)).startswith("_")]
        if drift:
            return _die(
                "注册表存在且有 %d 处指纹/缺失差异：%s\n"
                "  这是「判据已改但没走入口」的状态：合法变更走"
                " `rules import --force` 或 `rules delete`；"
                "adopt 只用于注册表缺失/损坏后的重建。"
                % (len(drift), ", ".join(sorted(drift)[:5])), 3)
        if not shared_drift:
            print("注册表与磁盘一致（%d 插件 / %d 规则），无需 adopt。"
                  % (len(cur.get("plugins") or {}), len(cur.get("rules") or {})))
            return 0
        print("共享层指纹待同步：%s（框架层，重签后生效）"
              % ", ".join(sorted(shared_drift)[:5]))
    if not getattr(args, "yes", False):
        print("将按磁盘现状重写 data/rules_registry.json："
              "把现有 plugins/ 与 selftest/ 全部登记（不改任何判据代码）。")
        return _die("需要 --yes 确认", 2)
    try:
        data = rule_registry.build_from_disk(KIT)
    except rule_registry.RegistryError as exc:
        return _die("无法按磁盘生成注册表：%s" % exc, 2)
    data["last_change"] = {
        "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "action": "adopt",
        "detail": "按磁盘现状登记 %d 个插件" % len(data["plugins"])}
    p = rule_registry.save(KIT, data)
    _refresh_registry_state()
    print(json.dumps({"result": "ok", "registry": _rel(p),
                      "plugins": len(data["plugins"]),
                      "rules": len(data["rules"])}, ensure_ascii=False))
    print("提示：注册表由入口受控维护——分发工具包前由维护者运行 "
          "`submit.py tools integrity_seal sign` 重签。")
    return 0


def _max_used_rule(data, rule=""):
    """注册表已用的最大规则号（E-04 工具坑②回流）。

    优先取与冲突规则同前缀家族（P/R/B/…）的最大号；该族不存在或冲突
    规则无编号时回退全表最大号。只用于报错提示——编写者报「P159 已被
    占用」时直接看到空号从哪开始，不用再跑一轮 `rules list`。
    """
    pref = re.match(r"^([A-Za-z]{1,4})\d+$", rule)
    pref = pref.group(1) if pref else ""
    best, n = "", -1
    for rid in (data.get("rules") or {}):
        m = re.match(r"^([A-Za-z]{1,4})(\d+)$", rid)
        if not m:
            continue
        if pref and m.group(1) != pref:
            continue
        if int(m.group(2)) > n:
            n = int(m.group(2))
            best = rid
    if best:
        return best
    if pref:
        return _max_used_rule(data)
    return ""


def _rules_import(args):
    """规则与自检臂成对导入：静态校验 → 落盘 → 装载 → 实跑臂 → bump → sync。"""
    import subprocess as _sp
    if not args.plugin or not args.selftest:
        return _die("rules import 需要 --plugin 与 --selftest（规则与自检臂"
                    "强制成对导入）", 2)
    for p in (args.plugin, args.selftest):
        if not os.path.isfile(p):
            return _die("草稿不存在：%s" % p, 2)
        try:
            _tmp_root.assert_outside_kit(p)
        except _tmp_root.TmpInsideKit:
            return _die("草稿 %s 在工具包内：规则草稿必须写在包外临时目录"
                        "（如 ../tmp/rule-draft/），再由入口导入"
                        % os.path.basename(p), 2)
    pname = os.path.basename(args.plugin)
    sname = os.path.basename(args.selftest)
    src_p = io.open(args.plugin, encoding="utf-8", newline="").read()
    src_s = io.open(args.selftest, encoding="utf-8", newline="").read()
    try:
        rec = rule_registry.parse_plugin(src_p, pname)
        rule_registry.validate_selftest(src_s, sname, pname)
    except rule_registry.RegistryError as exc:
        return _die("草稿不合规：%s" % exc, 2)

    data, err = rule_registry.try_load(KIT)
    if data is None:
        return _die("规则注册表不可用：%s（先跑 rules adopt --yes）" % err, 2)
    rule = rec["rule"]
    if rule in (data.get("core") or []):
        return _die("规则 %s 是 core 级内置规则，不允许插件声明" % rule, 3)
    owner = rule_registry.owner_of(data, rule)
    if owner and owner != pname and not args.force:
        # E-04 工具坑②回流：号冲突只报一句会让编写者再跑一轮 rules list
        # 找空号——报错直接附「当前最大已用规则号」。
        return _die("规则 %s 已被插件 %s 占用（当前最大已用规则号 %s）；"
                    "确需迁移加 --force"
                    % (rule, owner, _max_used_rule(data, rule)), 3)
    if pname in (data.get("plugins") or {}) and not args.force:
        return _die("插件 %s 已存在；确需替换加 --force" % pname, 3)
    if owner and owner != pname and args.force:
        # 迁移归属到新插件名：旧插件文件若仍在盘，两份插件会同时声明同一
        # 规则，装载必报「规则重复声明」并整体回滚——与其让使用者面对一条
        # 裸报错再自己猜，不如写盘前就拦下并给出可执行解法
        #（2026-12-07 全包审计回流）。
        if os.path.exists(os.path.join(KIT, "plugins", owner)):
            return _die(
                "规则 %s 仍被旧插件 plugins/%s 占用且其文件在盘：直接导入会让"
                "两份插件同时声明规则 %s，装载报「规则重复声明」并回滚。"
                "解法：先删除旧插件，再用新草稿重跑本命令——"
                "`submit.py rules delete %s --tmp <临时目录> --yes`"
                "（旧插件与同名自检臂会归档到 tmp/待删除/，可回溯）"
                % (rule, owner, rule, rule), 3)
    if not getattr(args, "yes", False):
        print("将导入 %s → 规则 %s（%s）" % (pname, rule, rec["severity"]))
        print("  自检臂 %s" % sname)
        return _die("需要 --yes 确认（写盘后须由维护者重签）", 2)

    # 临时根必须在**写盘之前**解析：缺 --tmp 或落在包内时立刻失败。放到写盘
    # 之后曾造成「半导入」——插件与注册表已改、policy 未 bump、自检臂未实跑，
    # 且不回滚，下一次重试还被「插件已存在」的提示误导。dry-run（无 --yes）
    # 不写盘也不需要 --tmp，所以位置只能在 --yes 之后、落盘之前。
    try:
        tmp = _tmp_root.require_tmp(getattr(args, "tmp", None))
    except _tmp_root.TmpInsideKit as exc:
        return _die(str(exc), 2)
    except RuntimeError as exc:
        return _die("%s（rules import 需要 --tmp）" % exc, 2)

    dst_p = os.path.join(KIT, "plugins", pname)
    dst_s = os.path.join(KIT, "selftest", sname)
    old_p = (io.open(dst_p, encoding="utf-8", newline="").read()
             if os.path.exists(dst_p) else None)
    old_s = (io.open(dst_s, encoding="utf-8", newline="").read()
             if os.path.exists(dst_s) else None)
    old_reg = json.dumps(data, ensure_ascii=False, sort_keys=True)

    def _rollback(msg, code=2):
        try:
            if old_p is None:
                if os.path.exists(dst_p):
                    os.remove(dst_p)
            else:
                _atomic_write(dst_p, old_p)
            if old_s is None:
                if os.path.exists(dst_s):
                    os.remove(dst_s)
            else:
                _atomic_write(dst_s, old_s)
            rule_registry.save(KIT, json.loads(old_reg))
            _refresh_registry_state()
        except Exception as exc2:
            return _die("%s；且回滚失败：%s（请人工核对 plugins/ 与注册表）"
                        % (msg, exc2), 3)
        return _die("%s（已回滚）" % msg, code)

    try:
        _atomic_write(dst_p, src_p)
        _atomic_write(dst_s, src_s)
        # 注册表变更构造已收进 core（第五批 5a）：纯函数返回 new，
        # CLI 只负责落盘与后续流程。
        new = rule_registry.apply_import(data, rec, pname, sname,
                                         src_p, src_s)
        rule_registry.save(KIT, new)
        _refresh_registry_state()
    except Exception as exc:
        return _rollback("写入失败：%s" % exc)

    try:
        plugins, _skipped = loader.discover(KIT)
    except loader.PluginError as exc:
        # 兜底提示：前置拦截只覆盖「注册表里的旧 owner」，若盘上还有**未
        # 登记**的散件声明同一规则，重复声明会在装载期才暴露——这里把
        # 解法直接写进报错，不让使用者拿着裸 traceback 猜。
        hint = ("（规则重复声明通常意味着盘上还有别的插件文件声明同一规则："
                "先 `submit.py rules delete <规则号> --tmp <临时目录> --yes` "
                "删除旧插件，再重新导入）") if "重复声明" in str(exc) else ""
        return _rollback("导入后装载失败：%s%s" % (exc, hint))
    if not [p for p in plugins if p["id"] == rec["plugin"]]:
        return _rollback("导入后未发现插件 %s" % rec["plugin"])

    try:
        r = _sp.run([sys.executable, "-u", "-X", "utf8", dst_s, "--tmp", tmp],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=300)
    except _sp.TimeoutExpired:
        return _rollback("自检臂超时（300s 未退出）——按失败回滚")
    if r.returncode != 0:
        sys.stderr.write(r.stdout or "")
        sys.stderr.write(r.stderr or "")
        return _rollback("自检臂未通过（注入转红 / 还原转绿不成立）")

    n = _policy_bump_and_sync()
    print(json.dumps({"result": "ok", "rule": rule, "plugin": pname,
                      "selftest": sname, "plugins": n}, ensure_ascii=False))
    print("提示：注册表与插件已变更，须由维护者运行 "
          "`submit.py tools integrity_seal sign` 重签后，才对分发生效。")
    return 0


def _rules_delete(args):
    """按规则号删除：插件与自检臂归档到 tmp/待删除，注册表同步移除。"""
    rule = (getattr(args, "rule_id", None) or "").strip().upper()
    if not rule:
        return _die("rules delete 需要规则号，如：rules delete P75", 2)
    data, err = rule_registry.try_load(KIT)
    if data is None:
        return _die("规则注册表不可用：%s" % err, 2)
    if rule in (data.get("core") or []):
        return _die("规则 %s 是 core 级内置规则，不能经插件删除" % rule, 3)
    owner = rule_registry.owner_of(data, rule)
    if not owner:
        return _die("规则 %s 在注册表里没有插件归属" % rule, 3)
    # 先在确认之前解析临时根：缺 --tmp / 落包内是参数错误，应立刻暴露，
    # 不能让用户先看一遍「将删除…」再被告知参数不全。
    try:
        tmp = _tmp_root.require_tmp(getattr(args, "tmp", None))
    except _tmp_root.TmpInsideKit as exc:
        return _die(str(exc), 2)
    except RuntimeError as exc:
        return _die("%s（rules delete 需要 --tmp）" % exc, 2)
    if not getattr(args, "yes", False):
        print("将删除规则 %s（插件 plugins/%s 与同名自检臂）" % (rule, owner))
        return _die("需要 --yes 确认", 2)

    dst_p = os.path.join(KIT, "plugins", owner)
    dst_s = os.path.join(KIT, "selftest", owner)
    old_p = (io.open(dst_p, encoding="utf-8", newline="").read()
             if os.path.exists(dst_p) else None)
    old_s = (io.open(dst_s, encoding="utf-8", newline="").read()
             if os.path.exists(dst_s) else None)
    old_reg = json.dumps(data, ensure_ascii=False, sort_keys=True)
    moved = []

    def _restore_files():
        if old_p is not None and not os.path.exists(dst_p):
            _atomic_write(dst_p, old_p)
        if old_s is not None and not os.path.exists(dst_s):
            _atomic_write(dst_s, old_s)
        rule_registry.save(KIT, json.loads(old_reg))
        _refresh_registry_state()

    try:
        for path in (dst_p, dst_s):
            if os.path.exists(path):
                moved.append(_tmp_root.archive_delete(
                    path, label="rule-del-%s" % rule, tmp=tmp))
        # 注册表变更构造已收进 core（第五批 5a）：纯函数返回 new。
        new = rule_registry.apply_delete(data, rule, owner)
        rule_registry.save(KIT, new)
        _refresh_registry_state()
        plugins, _skipped = loader.discover(KIT)
    except (loader.PluginError, OSError, ValueError) as exc:
        _restore_files()
        return _die("删除失败：%s（已回滚）" % exc, 2)

    n = _policy_bump_and_sync()
    print(json.dumps({"result": "ok", "rule": rule, "plugin": owner,
                      "archived": [x for x in moved if x],
                      "plugins": n}, ensure_ascii=False))
    print("提示：须由维护者 `submit.py tools integrity_seal sign` 重签。")
    return 0


def cmd_rules(args):
    action = (getattr(args, "action", None) or "list").strip().lower()
    handlers = {"list": _rules_list, "diff": _rules_diff,
                "adopt": _rules_adopt, "import": _rules_import,
                "delete": _rules_delete}
    fn = handlers.get(action)
    if not fn:
        return _die("未知 rules 动作：%s（list/diff/adopt/import/delete）"
                    % action, 3)
    return fn(args)


