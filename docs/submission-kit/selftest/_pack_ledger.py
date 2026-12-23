# -*- coding: utf-8 -*-
"""自检：pack 交付台账（core/pack git 绑定 + pack-ledger.jsonl）。

FEEDBACK 2026-12 回流钉死七条行为：
  ① git_state 在真仓库上返回 40 位 HEAD 与条目 last_commit；
  ② dir_sha256 确定性：同目录两次一致，改一个字节即变；
  ③ append_ledger 逐笔追加且计数正确；
  ④ rotate_zips 豁免 pack-ledger.jsonl 与 manifest.json（其余条目清除）；
  ⑤ next_zip_name 以 ledger 历史为准单向递增——清场删掉 r1 后不得复用
    （REG397 补记）；
  ⑥ append_index 追加 dist/INDEX.jsonl 且 rotate 豁免之；
  ⑦ _empty_pack_problem：0 条目 / <5KB / 坏 zip 判问题，正常包放行
    （REG397 r5 空包事故）。
"""
import argparse
import datetime as _dt
import io
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from core import pack                                         # noqa: E402

fails = []
total = [0]


def chk(name, ok, detail=""):
    total[0] += 1
    print("%-4s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def main():
    ap = argparse.ArgumentParser(description="pack 交付台账自检")
    ap.add_argument("--tmp", required=True)
    args = ap.parse_args()
    tmp_root = os.path.abspath(args.tmp)
    os.makedirs(tmp_root, exist_ok=True)

    # ① git_state：真仓库（KIT 在仓库内）→ 40 位 hash + subject
    head, lasts, dirty = pack.git_state(KIT, ["core/pack.py", "no/such/path"])
    chk("git_state 返回 HEAD",
        bool(head) and len(head.split(" ", 1)[0]) == 40, (head or "")[:50])
    hc, _, subj = head.partition(" ")
    lc = lasts.get("core/pack.py") or ""
    chk("git_state last_commit 为触及该文件的 40 位提交",
        len(lc) == 40, lc[:12])
    chk("git_state 未跟踪路径 last_commit=None",
        lasts.get("no/such/path") is None)
    chk("git_state dirty 集合可空可非空", isinstance(dirty, set))
    head2, _, _ = pack.git_state(tmp_root, [])
    chk("git_state 在仓库子目录同样返回 HEAD",
        bool(head2) and head2.partition(" ")[0] == hc, (head2 or "")[:16])

    # ② dir_sha256 确定性
    d1 = os.path.join(tmp_root, "pack-ledger-dir")
    shutil.rmtree(d1, ignore_errors=True)
    os.makedirs(os.path.join(d1, "sub"))
    for rel in ("a.txt", "sub/b.txt"):
        with io.open(os.path.join(d1, rel), "w", encoding="utf-8",
                     newline="\n") as fh:
            fh.write("内容\n")
    s1 = pack.dir_sha256(d1)
    s2 = pack.dir_sha256(d1)
    chk("dir_sha256 同目录两次一致", s1 == s2 and len(s1) == 64)
    with io.open(os.path.join(d1, "a.txt"), "a", encoding="utf-8",
                 newline="\n") as fh:
        fh.write("x")
    chk("dir_sha256 内容变化即变", pack.dir_sha256(d1) != s1)

    # ③ append_ledger 逐笔追加
    out_dir = os.path.join(tmp_root, "pack-ledger-dist")
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    n1 = pack.append_ledger(out_dir, {"ts": "t1", "kind": "pack", "zip": "a.zip"})
    n2 = pack.append_ledger(out_dir, {"ts": "t2", "kind": "pack", "zip": "b.zip"})
    with io.open(os.path.join(out_dir, "pack-ledger.jsonl"), encoding="utf-8") as fh:
        lines = [json.loads(x) for x in fh if x.strip()]
    chk("append_ledger 计数递增", n1 == 1 and n2 == 2, "%d/%d" % (n1, n2))
    chk("append_ledger 两笔可回读", [x["zip"] for x in lines] == ["a.zip", "b.zip"])

    # ④ rotate_zips 豁免台账与 manifest
    with io.open(os.path.join(out_dir, "manifest.json"), "w",
                 encoding="utf-8", newline="\n") as fh:
        fh.write("{}")
    with io.open(os.path.join(out_dir, "junk.zip"), "w",
                 encoding="utf-8", newline="\n") as fh:
        fh.write("junk")
    pack.rotate_zips(out_dir, say=lambda *a: None)
    kept = sorted(os.listdir(out_dir))
    chk("rotate 豁免 manifest+ledger、清除其余",
        kept == ["manifest.json", "pack-ledger.jsonl"], ",".join(kept))

    # ⑤ next_zip_name 单向递增：ledger 历史含 r2，dist 现存 r1 → 下一号 r3；
    #   再模拟清场把 dist 全删 → 仍 r3（编号不因文件消失而回收）。
    today = _dt.date.today().strftime("%Y%m%d")
    with io.open(os.path.join(out_dir, "pack-ledger.jsonl"), "a",
                 encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"kind": "pack",
                             "zip": "submission-%s-r1.zip" % today}) + "\n")
        fh.write(json.dumps({"kind": "pack",
                             "zip": "submission-%s-r2.zip" % today}) + "\n")
    with io.open(os.path.join(out_dir, "submission-%s-r1.zip" % today),
                 "w", encoding="utf-8", newline="\n") as fh:
        fh.write("x")
    n1 = pack.next_zip_name(out_dir)
    chk("next_zip_name ledger r2 + dist r1 → r3",
        n1 == "submission-%s-r3.zip" % today, n1)
    os.remove(os.path.join(out_dir, "submission-%s-r1.zip" % today))
    n2 = pack.next_zip_name(out_dir)
    chk("next_zip_name 清场后不复用 r1/r2", n2 == n1, n2)
    chk("next_zip_name 不同日从 r1 起",
        pack._used_pack_seq(out_dir, "20000101") == set())

    # ⑤b 拆分形态编号占用（2026-12-23）：part 命名与批目录名都占号，
    #   4/5 不得被当作空闲号回收（清场/复打时不会撞上拆分批）。
    with io.open(os.path.join(out_dir, "pack-ledger.jsonl"), "a",
                 encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"kind": "pack", "zip": "submission-%s-r4-part1.zip"
                             % today}) + "\n")
    bd = os.path.join(out_dir, "submission-%s-r5" % today)
    os.makedirs(bd, exist_ok=True)
    used = pack._used_pack_seq(out_dir, today)
    chk("part 记录 + 批目录 r5 都占号 → used={1,2,4,5}",
        used == {1, 2, 4, 5}, sorted(used))
    os.rmdir(bd)

    # ⑥ append_index：追加计数 + rotate 豁免
    i1 = pack.append_index(out_dir, {"ts": "t1", "name": "submission-%s-r3.zip"
                                     % today, "sha256": "a" * 64, "bytes": 9})
    i2 = pack.append_index(out_dir, {"ts": "t2", "name": "b.zip"})
    with io.open(os.path.join(out_dir, "INDEX.jsonl"), encoding="utf-8") as fh:
        ilines = [json.loads(x) for x in fh if x.strip()]
    chk("append_index 计数递增", i1 == 1 and i2 == 2, "%d/%d" % (i1, i2))
    chk("append_index 两笔可回读",
        [x["name"] for x in ilines] ==
        ["submission-%s-r3.zip" % today, "b.zip"])
    pack.rotate_zips(out_dir, say=lambda *a: None)
    kept2 = sorted(os.listdir(out_dir))
    chk("rotate 豁免 INDEX.jsonl",
        "INDEX.jsonl" in kept2, ",".join(kept2))

    # ⑦ _empty_pack_problem：空包 / 小包 / 坏 zip 拒，正常包放行
    ep = os.path.join(tmp_root, "pack-empty-cases")
    shutil.rmtree(ep, ignore_errors=True)
    os.makedirs(ep)
    z_empty = os.path.join(ep, "empty.zip")
    with zipfile.ZipFile(z_empty, "w") as zf:
        pass
    chk("_empty_pack_problem 0 条目判空",
        pack._empty_pack_problem(z_empty) is not None)
    z_small = os.path.join(ep, "small.zip")
    with zipfile.ZipFile(z_small, "w") as zf:
        zf.writestr("only.txt", "x" * 100)
    chk("_empty_pack_problem <5KB 判空",
        pack._empty_pack_problem(z_small) is not None)
    z_ok = os.path.join(ep, "ok.zip")
    with zipfile.ZipFile(z_ok, "w", zipfile.ZIP_STORED) as zf:
        zf.writestr("a.txt", "y" * (6 * 1024))
    chk("_empty_pack_problem 正常包放行",
        pack._empty_pack_problem(z_ok) is None)
    z_bad = os.path.join(ep, "bad.zip")
    with io.open(z_bad, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("not a zip")
    chk("_empty_pack_problem 坏 zip 判问题",
        pack._empty_pack_problem(z_bad) is not None)

    # ⑧ H-03 #6 回流：同名工具包 zip 已存在 → pack_kit 抛 KitZipExists；
    #    稿件包分支捕获后沿用现有 zip（_existing_kit_record 现算字段）。
    kd = os.path.join(tmp_root, "pack-kit-exists")
    shutil.rmtree(kd, ignore_errors=True)
    os.makedirs(kd)
    zname = "submission-kit-v9999-20261216.zip"
    zp = os.path.join(kd, zname)
    with zipfile.ZipFile(zp, "w") as zf:
        zf.writestr("a.txt", "x")
        zf.writestr("b.txt", "y")
    rec = pack._existing_kit_record(zp, kd)
    chk("⑧ 沿用记录：name/files/version/bytes/sha256",
        rec["name"] == zname and rec["files"] == 2
        and rec["version"] == "9999"
        and rec["bytes"] == os.path.getsize(zp)
        and len(rec["sha256"]) == 64,
        "%s/%s" % (rec["files"], rec["version"]))
    chk("⑧ 无上一轮 manifest 时 build_id 置空", rec["build_id"] == "")
    with io.open(os.path.join(kd, "manifest.json"), "w",
                 encoding="utf-8", newline="\n") as fh:
        json.dump({"kit": {"name": zname, "build_id": "BID-1"}}, fh)
    rec2 = pack._existing_kit_record(zp, kd)
    chk("⑧ manifest 同名工具包续用 build_id", rec2["build_id"] == "BID-1")
    chk("⑧ KitZipExists 是 RuntimeError 子类",
        issubclass(pack.KitZipExists, RuntimeError))
    bad_zip = os.path.join(kd, "submission-kit-v9999-20261217.zip")
    with io.open(bad_zip, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("not a zip")
    try:
        pack._existing_kit_record(bad_zip, kd)
        bad_ok = False
    except RuntimeError:
        bad_ok = True
    chk("⑧ 现有 zip 损坏时拒绝沿用（报错而非静默）", bad_ok)

    # 干净收场
    shutil.rmtree(d1, ignore_errors=True)
    shutil.rmtree(out_dir, ignore_errors=True)
    shutil.rmtree(ep, ignore_errors=True)
    shutil.rmtree(kd, ignore_errors=True)

    print("\nFAIL %d / 断言 %d" % (len(fails), total[0]))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
