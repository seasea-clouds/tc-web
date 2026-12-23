# -*- coding: utf-8 -*-
"""自检：入口自愈（工具级臂，`selftest --kit` 才跑）。

钉死十二件事（用户 2026-11-19 口径：每次运行立刻复原，只有维护者可改）：

  ① 框架文件被**修改** → 从 sealed.zip 逐字节还原；
  ② 框架文件被**删除** → 还原；
  ③ 清单外新增（根层 / core/ 里凭空多出的 .py）→ 归档到 `待删除/`；
  ④ 判据插件被手改（与注册表 sha 不符）→ 归档，且本轮阻断（缺这条判据）；
  ⑤ 维护者模式（本机有 `.keys/seal.key`）→ 跳过自愈，改动留给他重签；
  ⑥ `rules import` 合法改写的自检臂（与注册表一致）→ 不还原、不归档
     （2026-12-05 修：自检臂不在 SEALED）；
  ⑦ sealed.zip 的成员被改（zip 不在签名内）→ 不落盘、阻断，记入 untrusted；
  ⑧ 未登记插件 + 没有 --tmp → 拦下出结论的命令（check / pack / selftest，C01），
     其余命令照常执行；
  ⑨ 根层杂项 + 没有 --tmp → 只提示，不阻断；
  ⑩ SEALED 文件被改 → 入口还原后把本次命令按干净字节重跑一次；
  ⑪ 机制层不可信 → 入口对 `rules` 也不放行，且不拿不可信的字节覆盖磁盘；
  ⑫ 登记插件缺失 → 拦下出结论的命令，其余命令放行（否则无法重新 import）。

  ⑩–⑫ 与 ⑧ 的入口层断言都在子进程里跑**真实入口**（隔离树的公钥换成
  测试公钥）。

隔离树用**临时密钥**签清单，不复制真私钥、不碰真工作区。
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from core import ed25519, integrity, selfheal          # noqa: E402

SKIP = {".keys", ".git", "__pycache__", ".cache", ".state", "tmp", ".clean",
        "template"}
fails = []
total = [0]


def check(name, ok, detail=""):
    total[0] += 1
    print("%-4s %-44s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def _argv_tmp():
    for i, a in enumerate(sys.argv):
        if a == "--tmp" and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        if a.startswith("--tmp="):
            return a.split("=", 1)[1]
    return None


def _copy(src, dst):
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        if name in SKIP:
            continue
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            _copy(s, d)
        else:
            shutil.copy2(s, d)


def main():
    tmp = _argv_tmp()
    if not tmp:
        print("需要 --tmp <目录>：本臂要造隔离工具包")
        return 2
    base = os.path.join(os.path.abspath(tmp), "selfheal-arm")
    if os.path.isdir(base):
        shutil.rmtree(base)
    dst = os.path.join(base, "kit")
    scratch = os.path.join(base, "scratch")
    os.makedirs(scratch, exist_ok=True)
    _copy(KIT, dst)

    # 临时密钥签新格式清单（旧公钥换成本次测试公钥）。测试公钥同时写进
    # 隔离副本的 core/integrity.py：⑩–⑫ 要在子进程里跑入口，子进程按
    # 文件里的公钥验签。只动隔离副本，真包的公钥行不碰。
    seed = ed25519.generate_seed()
    pub = ed25519.public_key(seed)
    ipath = os.path.join(dst, "core", "integrity.py")
    _src = io.open(ipath, encoding="utf-8", newline="").read()
    _src, _n = re.subn(r'(?m)^PUBLIC_KEY_HEX = "[0-9a-f]{64}"$',
                       'PUBLIC_KEY_HEX = "%s"' % pub.hex(), _src)
    assert _n == 1, "隔离副本 core/integrity.py 应恰有一行 PUBLIC_KEY_HEX"
    io.open(ipath, "w", encoding="utf-8", newline="").write(_src)
    man = integrity.build_manifest(dst, os.path.join(dst, "data", "glossary.db"))
    integrity.PUBLIC_KEY_HEX = pub.hex()
    io.open(os.path.join(dst, "data", "integrity.json"), "wb").write(
        integrity.manifest_bytes(man))
    io.open(os.path.join(dst, "data", "integrity.sig"), "wb").write(
        integrity.sign_manifest(seed, man))
    io.open(os.path.join(dst, "data", "sealed.zip"), "wb").write(
        integrity.pack_sealed_zip(dst))

    check("清单：sealed/tracked/assets 三段齐全",
          bool(man["sealed"]) and bool(man["tracked"])
          and "assets" in man,
          "%d/%d/%d" % (len(man["sealed"]), len(man["tracked"]),
                        len(man.get("assets") or {})))
    check("隔离树为编写者模式（无 .keys）", not selfheal.is_maintainer(dst))

    # ① 改
    target = "core/consts/thresholds.py"
    p = os.path.join(dst, target.replace("/", os.sep))
    orig = open(p, "rb").read()
    open(p, "ab").write(b"\n# evil\n")
    rep = selfheal.heal(dst, tmp=scratch)
    check("改框架文件 → 逐字节还原",
          target in rep["restored"] and open(p, "rb").read() == orig)

    # ② 删
    victim = "tools/db_diff.py"
    vp = os.path.join(dst, victim.replace("/", os.sep))
    os.remove(vp)
    rep = selfheal.heal(dst, tmp=scratch)
    check("删框架文件 → 还原", victim in rep["restored"] and os.path.isfile(vp))

    # ③ 增（根层 + core/）
    r = os.path.join(dst, "root-evil.txt")
    c = os.path.join(dst, "core", "evil_extra.py")
    io.open(r, "w", encoding="utf-8", newline="\n").write("x\n")
    io.open(c, "w", encoding="utf-8", newline="\n").write("# x\n")
    rep = selfheal.heal(dst, tmp=scratch)
    check("清单外新增 → 归档（根层 + core/）",
          not os.path.exists(r) and not os.path.exists(c)
          and "root-evil.txt" in rep["archived"]
          and "core/evil_extra.py" in rep["archived"])

    # ④ 手改判据
    plug = sorted(man["tracked"])[0]
    pp = os.path.join(dst, plug.replace("/", os.sep))
    open(pp, "ab").write(b"\n# evil plugin\n")
    rep = selfheal.heal(dst, tmp=scratch)
    check("手改判据 → 归档（注册表 sha 不符）",
          not os.path.exists(pp) and plug in rep["archived"])

    check("手改判据 → 归档之外还要阻断（本轮缺这条判据）",
          any(plug in b for b in rep["blocking"]), "%s" % rep["blocking"][:1])

    def _entry(*args, **kw):
        """在隔离树里跑一次真实入口（子进程，编写者模式）→ (rc, stderr, stdout)。

        pyflags：解释器开关，默认 -X utf8。入口还原文件后会带着同样的开关把
        自己重跑一次，⑩ 顺便钉住这一点。
        """
        # 入口还原文件后重跑自己时，靠环境变量 SUBMIT_KIT_SELFHEALED 防循环。本臂
        # 若是从这样一个父进程启动的，标记会被继承，子进程就不再重跑——去掉它，
        # 断言不依赖启动本臂的方式。
        _env = {k: v for k, v in os.environ.items() if k != "SUBMIT_KIT_SELFHEALED"}
        _env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run(
            [sys.executable] + kw.get("pyflags", ["-X", "utf8"])
            + [os.path.join(dst, "submit.py")] + list(args),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=base, env=_env)
        return r.returncode, (r.stderr or ""), (r.stdout or "")

    # 下面凡是**原地覆盖**已有文件（sealed.zip、臂、注册表、框架文件）都走
    # integrity.write_bytes：文件刚被杀毒/索引映射时截断重写会报 errno 22
    # （2026-12-05 实测，本臂在高负载机器上因此崩过一次）。新建文件不受影响。

    # ⑥ 合法导入改写的自检臂：与注册表一致 → 不还原、不归档（2026-12-05 修：
    #    此前 selftest/*.py 整目录封签，rules import 改写自检臂后，下一次入口
    #    会把新臂「还原」成旧版、再按注册表指纹归档——合法导入必被拆掉）。
    #    模拟：臂与注册表同步更新，清单（未重签）里不再是臂的字节。
    #    先把 ④ 归档掉的插件从真包拷回，免得「判据缺失」混进本例的阻断项。
    shutil.copy2(os.path.join(KIT, plug.replace("/", os.sep)), pp)
    reg_p = os.path.join(dst, "data", "rules_registry.json")
    with io.open(reg_p, encoding="utf-8") as fh:
        reg = json.load(fh)
    arms_reg = sorted(reg.get("selftest") or {})
    if arms_reg:
        arm_name = arms_reg[0]
        arm_rel = "selftest/" + arm_name
        arm_p = os.path.join(dst, arm_rel.replace("/", os.sep))
        with open(arm_p, "rb") as fh:
            arm_new = fh.read() + b"\n# legit re-import\n"
        integrity.write_bytes(arm_p, arm_new)
        reg["selftest"][arm_name]["sha256"] = hashlib.sha256(arm_new).hexdigest()
        integrity.write_bytes(reg_p, (json.dumps(
            reg, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        check("自检臂不在 SEALED（与插件成对登记在注册表）",
              arm_rel not in man["sealed"], arm_rel)
        rep = selfheal.heal(dst, tmp=scratch)
        check("合法导入改写的自检臂 → 不还原、不归档",
              arm_rel not in rep["restored"] and arm_rel not in rep["archived"]
              and not rep["blocking"]
              and open(arm_p, "rb").read() == arm_new,
              "%s %s" % (rep["restored"][:2], rep["errors"][:2]))
    else:
        check("注册表登记了自检臂（本例的前提）", False, "selftest 表为空")

    # ⑦ 还原归档不可信：sealed.zip 的成员被改（zip 不在签名内）→ 不落盘、阻断
    zp = os.path.join(dst, "data", "sealed.zip")
    with open(zp, "rb") as fh:
        good_zip = fh.read()
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(good_zip)) as zin, \
            zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == target:
                data += b"# evil in zip\n"
            zout.writestr(item, data)
    integrity.write_bytes(zp, buf.getvalue())
    integrity.write_bytes(p, b"# smashed on disk\n")
    rep = selfheal.heal(dst, tmp=scratch)
    check("归档成员被改 → 不落盘、阻断（不以被改的字节覆盖机制层）",
          target not in rep["restored"]
          and b"evil in zip" not in open(p, "rb").read()
          and any(target in b for b in rep["blocking"]),
          "%s %s" % (rep["restored"], rep["blocking"][:1]))
    check("归档成员被改 → 记入 untrusted（机制层不可信）",
          rep["untrusted"] == [target], "%s" % rep["untrusted"][:2])
    integrity.write_bytes(zp, good_zip)
    rep = selfheal.heal(dst, tmp=scratch)
    check("归档换回后 → 正常还原",
          target in rep["restored"] and open(p, "rb").read() == orig)

    # ⑩ 入口层：SEALED 文件被改 → 入口还原后把本次命令按干净字节重跑一次
    #    （模块级 import 早于自愈：不重跑的话，本进程内存里可能已经是改过的模块）。
    #    常见的解释器开关各试一遍：重跑要照搬父进程的开关，而 -X utf8 这种
    #    不带值的选项在 sys._xoptions 里是 True，照搬的代码在这里出过 TypeError。
    for _pf in (["-X", "utf8"], [], ["-u", "-X", "utf8"], ["-B"],
                ["-I", "-X", "utf8"], ["-O", "-X", "utf8"]):
        integrity.write_bytes(p, orig + b"\n# evil again\n")
        rc, err, _out = _entry("version", pyflags=_pf)
        check("SEALED 被改 → 入口还原并重跑 %s（rc=0、文件回到原字节）"
              % (" ".join(_pf) or "（无开关）"),
              rc == 0 and "按干净字节重跑" in err and open(p, "rb").read() == orig,
              "rc=%d %s" % (rc, err[-110:]))
    rc, err, _out = _entry("version")
    check("还原之后 → 再次调用不再还原、不再重跑",
          rc == 0 and "[自愈]" not in err, "rc=%d %s" % (rc, err[-110:]))

    # ⑪ 入口层：机制层不可信 → 连 rules 也不放行。另挑一个不在入口模块级
    #     import 路径上的成员（README.md）造现场——机制层代码本身被砸时，
    #     入口在自愈之前就已经 import 失败，测不到自愈的判断。
    readme = os.path.join(dst, "README.md")
    with open(readme, "rb") as fh:
        readme_orig = fh.read()
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(good_zip)) as zin, \
            zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "README.md":
                data += b"\n<!-- evil in zip -->\n"
            zout.writestr(item, data)
    integrity.write_bytes(zp, buf.getvalue())
    integrity.write_bytes(readme, b"# smashed on disk\n")
    rc, err, _out = _entry("rules", "list", "--json")
    check("机制层不可信 → 入口对 rules 也不放行（rc=2、点名）",
          rc == 2 and "无法可信还原 README.md" in err,
          "rc=%d %s" % (rc, err[-110:]))
    rc, err, _out = _entry("version")
    check("机制层不可信 → 普通命令同样拒绝", rc == 2 and "C01" in err, "rc=%d" % rc)
    check("机制层不可信 → 不拿不可信的字节覆盖磁盘文件",
          open(readme, "rb").read() == b"# smashed on disk\n")
    integrity.write_bytes(zp, good_zip)
    integrity.write_bytes(readme, readme_orig)

    # ⑧ 未登记插件 + 没有 --tmp：文件留在原地（无法归档），必须拦下出结论的
    #    命令——此前入口把自愈的 errors 吞掉，未登记插件照常参与判读。出结论
    #    的命令要有一个最小条目可指。
    _ed = os.path.join(base, "entryB", "work", "regulation", "demo-slug", "content", "zh")
    os.makedirs(_ed)
    io.open(os.path.join(_ed, "demo-slug.mdx"), "w", encoding="utf-8", newline="\n").write(
        "---\nslug: demo-slug\ntitle: 测试\nexcerpt: 测试\n---\n\n正文。\n")
    rogue = os.path.join(dst, "plugins", "zz-unregistered.py")
    io.open(rogue, "w", encoding="utf-8", newline="\n").write("# rogue\n")
    real_resolve = selfheal.tmp_root.resolve_tmp

    def _no_tmp(*_a, **_k):
        raise selfheal.tmp_root.TmpInsideKit("模拟未传 --tmp")

    selfheal.tmp_root.resolve_tmp = _no_tmp
    try:
        rep = selfheal.heal(dst)
    finally:
        selfheal.tmp_root.resolve_tmp = real_resolve
    check("未登记插件 + 无 --tmp → 阻断（C01）",
          os.path.isfile(rogue)
          and any("plugins/zz-unregistered.py" in b for b in rep["blocking"]),
          "%s" % rep["blocking"][:1])
    # 出结论的命令一律以 C01 拒绝：check、省略子命令的隐式 check、pack、selftest。
    for _args in (["check", "entryB", "--json"], ["entryB", "--json"],
                  ["pack", "--root", "entryB"], ["selftest", "entryB"]):
        rc, err, _out = _entry(*_args)
        check("未登记插件（无 --tmp）→ 拦下出结论的命令：%s" % " ".join(_args[:2]),
              rc == 2 and "zz-unregistered.py" in err and "本次不出结论" in err,
              "rc=%d %s" % (rc, err[-110:]))
    # 不出结论的命令照常执行，阻断项列在 stderr——它们正是诊断与修复用的。第一版
    # 拦的是全部命令，writer 连 doctor 都看不了。rules diff 如实列出未登记插件
    # （rules list 自己的装载器照旧对坏文件报 C01，那是它的本职，不用它证明）。
    rc, err, sout = _entry("rules", "diff", "--json")
    check("未登记插件（无 --tmp）→ rules diff 照常执行：有提示、如实列出",
          "照常执行" in err and "zz-unregistered.py" in err and "zz-unregistered.py" in sout,
          "rc=%d %s" % (rc, (err or sout)[-110:]))
    rc, err, sout = _entry("doctor", "--json")
    check("未登记插件（无 --tmp）→ doctor 照常执行并在问题里点名",
          "本次不出结论" not in err and "照常执行" in err and "zz-unregistered.py" in sout,
          "rc=%d %s" % (rc, (err or sout)[-110:]))
    # version 自己的装载器是严格口径，照旧对坏文件报 C01（它的本职）：这里只证明
    # 入口没拦——没有「本次不出结论」的标题，且有照常执行的提示。
    rc, err, _out = _entry("version")
    check("未登记插件（无 --tmp）→ 入口不拦 version（装载器对坏文件报 C01 是本职）",
          "本次不出结论" not in err and "照常执行" in err, "rc=%d %s" % (rc, err[-110:]))
    rc, err, _out = _entry("rules", "list", "--json", "--tmp", scratch)
    check("未登记插件 + --tmp → 入口先归档再执行（照提示重跑即修复）",
          rc == 0 and not os.path.exists(rogue), "rc=%d %s" % (rc, err[-110:]))
    if os.path.exists(rogue):
        os.remove(rogue)

    # ⑫ 登记插件缺失 → 拦下出结论的命令（这条判据本轮没跑）；其余命令照常
    #     执行，编写者可据此重新 import 修复——否则「缺失 → 阻断」成了死锁。
    missing = sorted(man["tracked"])[-1]
    mp = os.path.join(dst, missing.replace("/", os.sep))
    with open(mp, "rb") as fh:
        missing_orig = fh.read()
    os.remove(mp)
    rep = selfheal.heal(dst, tmp=scratch)
    check("登记插件缺失 → 阻断（这条判据本轮没跑）",
          any(missing in b for b in rep["blocking"]), "%s" % rep["blocking"][:1])
    rc, err, _out = _entry("check", "entryB", "--json")
    check("登记插件缺失 → 入口以 C01 拒绝出结论",
          rc == 2 and missing in err, "rc=%d %s" % (rc, err[-110:]))
    rc, err, _out = _entry("rules", "list", "--json")
    check("登记插件缺失 → 入口对 rules 放行（可据此修复）", rc == 0,
          "rc=%d %s" % (rc, err[-110:]))
    rc, err, _out = _entry("version")
    check("登记插件缺失 → 不出结论的命令照常执行（有提示）",
          rc == 0 and missing in err, "rc=%d %s" % (rc, err[-110:]))
    integrity.write_bytes(mp, missing_orig)

    # ⑨ 根层杂项 + 没有 --tmp：只提示，不阻断（不影响判读）
    io.open(r, "w", encoding="utf-8", newline="\n").write("x\n")
    selfheal.tmp_root.resolve_tmp = _no_tmp
    try:
        rep = selfheal.heal(dst)
    finally:
        selfheal.tmp_root.resolve_tmp = real_resolve
    check("根层杂项 + 无 --tmp → 只提示不阻断",
          os.path.isfile(r) and not rep["blocking"]
          and any("root-evil.txt" in e for e in rep["errors"]),
          "%s" % rep["errors"][:1])
    os.remove(r)

    # ⑤ 维护者模式
    os.makedirs(os.path.join(dst, ".keys"), exist_ok=True)
    io.open(os.path.join(dst, ".keys", "seal.key"), "wb").write(b"0" * 32)
    rep = selfheal.heal(dst, tmp=scratch)
    check("维护者模式 → 跳过自愈",
          rep["mode"] == "maintainer" and not rep["restored"])

    print("\nFAIL %d / 断言 %d" % (len(fails), total[0]))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
