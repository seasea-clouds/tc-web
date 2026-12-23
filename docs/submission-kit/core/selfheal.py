# -*- coding: utf-8 -*-
"""入口自愈：编写者模式下把工具包还原到「封签 + 注册表」定义的状态。

用户口径（2026-11-19）：做不到禁止编写者改文件，那就**每次运行立刻复原**——
被修改/被删除的框架文件还原，名单之外的新增文件移入 `<tmp>/待删除/`；只有
维护者（持私钥）可以改。

三类状态机：

  * **维护者模式**：本机存在 `.keys/seal.key`。跳过自愈——维护者正在改代码，
    改动要能存活到他重签。`integrity` 仍会如实报告差异。
  * **编写者模式**：
      - 封签验签失败（清单/签名被改）→ 直接拒绝运行：清单已不可信，任何
        「按清单复原」都没有依据，只能从原始分发包重新解压。
      - SEALED 文件被改/被删 → 从 `data/sealed.zip` 逐字节还原；还原出的
        字节先与清单摘要比对（integrity.verified_member），对不上不落盘。
      - 清单外文件 → 归档到 `<tmp>/待删除/`。
      - 判据层以 `data/rules_registry.json` 为准：插件/自检臂的 sha 必须与
        注册表一致；不符的归档（无法还原内容——注册表只存 sha）。`rules
        import|delete` 会同步更新两者，所以刚导入的规则不会被误清。

哪些异常**阻断出结论**（rep["blocking"]）：会改变判读结论的——`plugins/` 下
未登记、指纹不符或缺失的文件，以及无法可信还原的机制层文件（后者另记入
rep["untrusted"]）。没有 `--tmp` 时它们无法归档，但「拒绝出结论」不需要
`--tmp`：入口据此让 check / pack / selftest 以 C01 退出，而不是带着顶替者或
缺席的判据继续。手改的登记插件即使归档了，本轮也缺这条判据，同样阻断。
其余清单外文件（根层杂项、孤儿自检臂）只提示，有 `--tmp` 才归档。

拦的范围由入口定，原则是「不出判读结论的命令照常执行」：rules（修复）、
plugin、doctor、integrity、version、tools 等不受影响，阻断项列在 stderr。
第一版拦的是全部命令，一跑就发现 writer 连 doctor 都看不了、也修不了；而且
触发面不小——注册表指纹按盘上字节算，从 git 重新检出时行尾一变（仓库的
.gitattributes 规定 *.py 用 LF）登记插件就对不上。机制层无法可信还原时例外：
任何命令都不放行，那时的修法是重新解压分发包，不是改判据。

为什么注册表不在 SEALED：编写者随时 `rules import` 必须能改写注册表；若它
受封签保护，下一次入口会把刚导入的规则还原掉。代价是「手写插件 + 手改注册表」
可以自洽绕过 import 的静态校验——这属判据面（编写者本就可写），由
`integrity` 的 tracked 偏离与审计追责，而不是靠私钥。

为什么与插件同名的自检臂也不在 SEALED：它们与插件成对登记在注册表、由
`rules import` 同步改写。若封进去，编写者每做一次合法导入，下一次入口就会把
新臂「还原」成封签时的旧版（新内容不备份），`rules diff` 再报指纹不符——
「随时导入」名存实亡。封签只收 `selftest/_*.py`（工具臂与台架）。

本模块零副作用之外的写入仅限：还原封签文件、归档清单外文件。
"""
import os
import zipfile

from core import integrity, rule_registry, tmp_root

PRIVATE_KEY = os.path.join(".keys", "seal.key")


def is_maintainer(kit_dir):
    """持私钥即维护者：维护者本机可自由改框架代码，靠重签定版。"""
    return os.path.isfile(os.path.join(kit_dir, PRIVATE_KEY))


def _sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def heal(kit_dir, tmp=None):
    """→ {"mode", "restored", "archived", "errors", "blocking", "untrusted", "fatal"}。

    `fatal` 非空表示清单不可信，调用方应拒绝继续运行。
    `blocking` 是 errors 里会改变判读结论的子集：非空时调用方对出结论的命令
    （check / pack / selftest）应以 C01 退出（无论有没有 --tmp），其余命令照常
    执行；`untrusted` 是其中「机制层无法可信还原」的部分，任何命令都不放行。
    `tmp` 为 None 时尝试从命令行 --tmp 解析；仍无则跳过归档（只做还原）。
    """
    rep = {"mode": "writer", "restored": [], "archived": [],
           "errors": [], "blocking": [], "untrusted": [], "fatal": ""}
    if is_maintainer(kit_dir):
        rep["mode"] = "maintainer"
        return rep

    man, err = integrity.load_manifest(kit_dir)
    if err:
        rep["fatal"] = err
        return rep

    if tmp is None:
        try:
            tmp = tmp_root.resolve_tmp(None)
        except tmp_root.TmpInsideKit:
            tmp = None

    def _err(msg, blocking=False):
        rep["errors"].append(msg)
        if blocking:
            rep["blocking"].append(msg)

    if "assets" not in man:
        rep["fatal"] = ("封签清单缺 assets 段：清单不可信，"
                        "请从原始分发包重新解压")
        return rep
    sealed = man.get("sealed") or {}
    zip_path = os.path.join(kit_dir, integrity.SEALED_ZIP)
    zf = zipfile.ZipFile(zip_path) if os.path.exists(zip_path) else None
    try:
        # ① 还原：SEALED 被改 / 被删。每个成员先与清单摘要比对——zip 本身
        #    不在签名内，被替换/损坏/停在旧版时不能把它装回机制层。
        for rel, want in sorted(sealed.items()):
            p = os.path.join(kit_dir, rel.replace("/", os.sep))
            got = _sha(p) if os.path.isfile(p) else None
            if got == want:
                continue
            data = integrity.verified_member(zf, rel, want) if zf else None
            if data is None:
                _err("无法可信还原 %s：sealed.zip 缺该成员，或其内容与封签"
                     "清单不符（请从原始分发包重新解压）" % rel, blocking=True)
                rep["untrusted"].append(rel)
                continue
            # 写出走 integrity.write_bytes：扫描器刚把文件映射进内存时，截断重写
            # 会报 errno 22（瞬时，实测持续中位 24 ms），那里会退避重试；持续
            # 失败才如实抛出。
            os.makedirs(os.path.dirname(p), exist_ok=True)
            integrity.write_bytes(p, data)
            rep["restored"].append(rel)

        # ② 归档：清单外文件（逐文件全集 = 运行时 + SEALED + assets + 注册表插件）
        allowed = integrity.allowed_files(kit_dir, man)
        for dirpath, dirnames, filenames in os.walk(kit_dir):
            dirnames[:] = [d for d in dirnames if d not in integrity.SKIP_DIRS]
            for name in filenames:
                if name.endswith(integrity.SKIP_SUFFIX):
                    continue
                p = os.path.join(dirpath, name)
                rel = integrity._rel(kit_dir, p)
                if rel in allowed or rel in integrity.SKIP_FILES:
                    continue
                if tmp is None:
                    # plugins/ 下的未登记文件会顶替或扰乱判据 → 阻断；
                    # 其余（根层杂项、孤儿自检臂）不影响判读 → 只提示。
                    _err("清单外文件未归档（缺 --tmp）：%s" % rel,
                         blocking=rel.startswith("plugins/"))
                    continue
                tmp_root.archive_delete(p, label="selfheal", tmp=tmp)
                rep["archived"].append(rel)

        # ③ 判据层：插件/自检臂 sha 必须与注册表一致
        data, _e = rule_registry.try_load(kit_dir)
        if data:
            for key, sub in (("plugins", "plugins"), ("selftest", "selftest")):
                for name, rec in (data.get(key) or {}).items():
                    rel = "%s/%s" % (sub, name)
                    p = os.path.join(kit_dir, rel.replace("/", os.sep))
                    want = str(rec.get("sha256") or "")
                    got = _sha(p) if os.path.isfile(p) else None
                    if got == want:
                        continue
                    # 插件缺席或被改 = 这条判据本轮没按登记的版本执行 → 阻断
                    # （归档之后等同缺失，同一口径）；自检臂不参与判读 → 只提示。
                    crit = (sub == "plugins")
                    if got is None:
                        _err("判据缺失：%s（注册表有登记，无内容备份，"
                             "请重新 import）" % rel, blocking=crit)
                    else:
                        if tmp is not None:
                            tmp_root.archive_delete(p, label="selfheal-plugin",
                                                    tmp=tmp)
                            rep["archived"].append(rel)
                            how = "已归档到 <tmp>/待删除/，可拷回"
                        else:
                            how = "缺 --tmp 未归档"
                        _err("判据与注册表不符（%s）：%s" % (how, rel),
                             blocking=crit)
    finally:
        if zf:
            zf.close()
    return rep
