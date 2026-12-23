# -*- coding: utf-8 -*-
"""完整性封签：机制层文件清单的签名、验签与还原（不依赖 git）。

**为什么不依赖 git**：分发给外部写作者的工具包通常不带 `.git`（体积、许可、
误操作），而「机制层被改」这件事必须能在**裸目录**里被发现。本模块只读文件
系统与 SQLite，不调用 git。

**两类文件，同一把尺**（口径见 README「治理」节）：

    SEALED   机制层：core/、submit.py、tools/、selftest/_*.py（工具臂与台架）、
             plugins/_*.py、README.md
             必须与签名清单**逐字节一致**。改动需私钥重签；分发后无私钥，
             因此「改了就验不过」。
    TRACKED  判据插件 plugins/*.py（不含 `_`）
             同样是**必须一致**：v500 起 verify 默认严格，判据插件的改动、
             缺失、新增都判失败，差异分类单独列出便于定位。维护者处于
             「改判据、待重签」的过渡态时可显式 strict=False 只看差异。

为什么 TRACKED 不再宽松：插件目录是判据面。宽松口径下，往包里丢一条规则、
或原地改一条判据，`check` 立刻按新判据出结论，而验签仍是绿的——工具包
分发给外部写作者之后，这等于「自带免检」。

**不在 SEALED 的判据层文件**：规则注册表 `data/rules_registry.json`，以及与
插件同名的自检臂 `selftest/<插件名>.py`。两者都由 `rules import|delete` 同步
改写，以「注册表 ↔ 磁盘上每个插件/自检臂的 sha256 自洽」为准（入口自愈、
`rules diff`、`doctor` 三处核对）。封进去的话，编写者每做一次合法导入，下一次
入口就会把新文件「还原」成封签时的旧版。封签只收 `selftest/_*.py`。

策略库（glossary.db）单独记**内容快照**：逐表有序行哈希 + `policy_version`。
表哈希变了而版本号没变 → 说明有人绕过工具直接写库（异常）；版本号也变了 →
正常变更，需核对 changeset 记录。

**还原**：`sign` 同时产出 `data/sealed.zip`（SEALED 文件的原始字节）。
SEALED 被改后可用它就地还原，不必有 git 历史。zip **不在签名内**（签名只
覆盖清单）：还原时每个成员先与清单摘要比对，对不上不落盘（verified_member）；
`verify` 另做整体对账（结果的 `zip_bad`），归档被替换、损坏或停在旧版都会
点名——此时从原始发布包重新取。

**信任根**：公钥硬编码在本文件 `PUBLIC_KEY_HEX`，其指纹另记在
`data/trust_anchor.txt` 与 README。包内一切都能被改，唯有「指纹与包外记录
是否一致」需要人核对一次——这是本方案无法自动化的部分，如实写在这里。
"""
import fnmatch
import hashlib
import io
import json
import os
import sqlite3
import time
import zipfile

from core import ed25519

MANIFEST = "data/integrity.json"
SIGNATURE = "data/integrity.sig"
SEALED_ZIP = "data/sealed.zip"
TRUST_ANCHOR = "data/trust_anchor.txt"

# 机制层：改它等于改判据引擎，必须持私钥重签
SEALED_GLOBS = ("core/*.py", "core/consts/*.py", "submit.py",
                # 2026-12-06 第二批入口拆分：入口命令层迁入 cli/ 包
                #（submit.py 只剩薄壳），整个 cli/ 属机制层。
                # fnmatch 的 * 可跨 `/`，"cli/*.py" 覆盖全部子层。
                "cli/*.py",
                "tools/*.py", "tools/hooks/*.py", "selftest/_*.py",
                "plugins/_*.py",
                # 本文件是框架约定与治理口径的唯一文档：只许维护者改并重签。
                # 编写者的建议写在 FEEDBACK.md（RUNTIME，可写、不入封签）。
                "README.md",
                # 规则注册表**不在此列**（v628）：编写者随时 `rules import`
                # 会同步改写注册表与插件；注册表若属 SEALED，入口自愈会把刚
                # 导入的规则还原掉，「随时导入」就无法成立。判据层的真源改为
                # 「注册表 ↔ 插件 sha 自洽」（见 allowed_files / selfheal）。
                # 与插件同名的自检臂 selftest/<插件名>.py 同理不在此列
                # （2026-12-05 修）：此前 `selftest/*.py` 整目录封签，合法导入
                # 改写自检臂后，下一次入口会把新臂还原成旧版、再按注册表归档。
                )
# 判据面：同样必须一致（verify 默认严格），差异单独分类便于定位
TRACKED_GLOBS = ("plugins/*.py",)
# 内容资产：逐文件登记摘要，但不打进 sealed.zip、不做自动还原
# （模板 48 语体积大；被改只报差异，维护者重签即可）
ASSET_PREFIX = "template/"
# 运行时文件：允许存在、不参与封签、不被自愈归档
RUNTIME_FILES = frozenset({
    # 编写者可直接写：建议与反馈的汇入口，不参与封签、不被自愈还原
    "FEEDBACK.md", ".gitignore",
    "data/glossary.db", "data/glossary.db-wal", "data/glossary.db-shm",
    "data/glossary.db-journal",
    "data/integrity.json", "data/integrity.sig", "data/sealed.zip",
    "data/trust_anchor.txt",
    # 判据层真源：由 rules import|delete 维护（入口受控写）
    "data/rules_registry.json",
    # 版本化人工否决表（词族运营数据，非代码）
    "tools/family_deny.json",
})

# 扫描时永远跳过的路径（运行时产物，不属于发布内容）
SKIP_DIRS = {"__pycache__", ".state", ".clean", ".cache", ".keys", "tmp"}
SKIP_SUFFIX = (".pyc", ".pyo", ".log", ".db-wal", ".db-shm")
SKIP_FILES = {MANIFEST, SIGNATURE, SEALED_ZIP, TRUST_ANCHOR,
              "data/glossary.db"}

# 首签后由 `submit.py tools integrity_seal` 的 keygen/sign 写入（32 字节公钥 hex）
PUBLIC_KEY_HEX = "8c873cd466e550f8502ab1825b65acfaafb5bcb0b1296e7bd425f0331fc45220"


def _rel(root, path):
    return os.path.relpath(path, root).replace("\\", "/")


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sealed_paths(root):
    """→ 排序后的 SEALED 相对路径（不读内容，便于快速判断集合）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(SKIP_SUFFIX):
                continue
            rel = _rel(root, os.path.join(dirpath, name))
            if rel in SKIP_FILES:
                continue
            if any(fnmatch.fnmatch(rel, pat) for pat in SEALED_GLOBS):
                out.append(rel)
    return sorted(out)


def tracked_paths(root, sealed=None):
    sealed = set(sealed or sealed_paths(root))
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(SKIP_SUFFIX):
                continue
            rel = _rel(root, os.path.join(dirpath, name))
            if rel in sealed or rel in SKIP_FILES:
                continue
            if any(fnmatch.fnmatch(rel, pat) for pat in TRACKED_GLOBS):
                out.append(rel)
    return sorted(out)


def asset_paths(root):
    """内容资产（template/ 整树）的逐文件相对路径。"""
    out = []
    base = os.path.join(root, "template")
    if not os.path.isdir(base):
        return out
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(SKIP_SUFFIX):
                continue
            out.append(_rel(root, os.path.join(dirpath, name)))
    return out


def scan(root):
    """→ {"sealed": {rel: sha}, "tracked": {rel: sha}, "assets": {rel: sha}}"""
    sealed = sealed_paths(root)
    out = {"sealed": {}, "tracked": {}, "assets": {}}
    for rel in sealed:
        with open(os.path.join(root, rel), "rb") as fh:
            out["sealed"][rel] = _sha256_bytes(fh.read())
    for rel in tracked_paths(root, set(sealed)):
        with open(os.path.join(root, rel), "rb") as fh:
            out["tracked"][rel] = _sha256_bytes(fh.read())
    for rel in asset_paths(root):
        with open(os.path.join(root, rel), "rb") as fh:
            out["assets"][rel] = _sha256_bytes(fh.read())
    return out


def load_manifest(root):
    """验签并返回清单 → (manifest, error)。error 非空时 manifest 不可信。"""
    mpath = os.path.join(root, MANIFEST)
    spath = os.path.join(root, SIGNATURE)
    if not os.path.exists(mpath) or not os.path.exists(spath):
        return None, "未封签：缺 %s 或 %s" % (MANIFEST, SIGNATURE)
    raw = open(mpath, "rb").read()
    sig = open(spath, "rb").read()
    try:
        pub = bytes.fromhex(PUBLIC_KEY_HEX)
    except ValueError:
        return None, "PUBLIC_KEY_HEX 不是合法 hex"
    if not ed25519.verify(pub, raw, sig):
        return None, "签名不成立：清单被改过，或用另一把私钥重签过"
    try:
        return json.loads(raw.decode("utf-8")), ""
    except ValueError:
        return None, "清单不是合法 JSON"


def allowed_files(root, manifest=None):
    """工具包内允许存在的逐文件全集（入口自愈与目录白名单共用）。

    = 运行时文件 + SEALED 清单 + template 资产 + **当前注册表登记的插件**。
    判据层以注册表为准（而不是签名时的 tracked 快照）：`rules import|delete`
    会同步更新两者，导入的规则因此不会被下一次入口当成「清单外文件」清掉。
    """
    man = manifest
    if man is None:
        man, _err = load_manifest(root)
    out = set(RUNTIME_FILES)
    if man:
        out |= set(man.get("sealed") or {})
        out |= set(man.get("assets") or {})
    from core import rule_registry
    data, _e = rule_registry.try_load(root)
    if data:
        for key in ("plugins", "shared"):
            for name in (data.get(key) or {}):
                if str(name).endswith(".py"):
                    out.add("plugins/" + name)
        # 自检臂与插件成对登记在注册表 selftest 表：同样视为白名单内，
        # 否则每个已导入规则的自检臂都会被 kit_hygiene 误报 H01「清单外文件」。
        for name in (data.get("selftest") or {}):
            if str(name).endswith(".py"):
                out.add("selftest/" + name)
    elif man:
        # 注册表缺失/损坏时回退到签名快照：否则 190+ 个插件会被判成
        # 「清单外」而整批归档（拆包）。只报 REGISTRY_ERROR 由 doctor 判红。
        out |= set(man.get("tracked") or {})
    return out


def db_snapshot(db_path):
    """→ {"policy_version": int, "tables": {表名: sha256}}；库缺失返回 None。

    表哈希按「表名 + 排序后的整行」计算，与页布局、VACUUM 无关——只反映
    逻辑内容（与 tools/db_diff.py 同口径，那边比的是 HEAD 副本）。
    """
    if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
        return None
    con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True)
    try:
        names = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        tables = {}
        for name in names:
            h = hashlib.sha256()
            h.update(name.encode("utf-8"))
            cols = [r[1] for r in con.execute(
                'PRAGMA table_info("%s")' % name)]
            bi = cols.index("build_id") if "build_id" in cols else -1
            # 按整行排序后再哈希：VACUUM 可能重排 rowid，不排序会让
            # 分发包里的净化快照被误判成「绕过工具写库」（2026-11-16 修）。
            # build_id 是打包时重算的构建产物，不属逻辑内容——分发包的
            # 库快照若把它算进去，接收方必然误报。
            rows = []
            for row in con.execute('SELECT * FROM "%s"' % name):
                if bi >= 0:
                    row = tuple("" if i == bi else v
                                for i, v in enumerate(row))
                rows.append(repr(row))
            for r in sorted(rows):
                h.update(r.encode("utf-8"))
            tables[name] = h.hexdigest()
        pv = 0
        if "meta" in names:
            row = con.execute("SELECT policy_version FROM meta").fetchone()
            pv = int(row[0]) if row else 0
        return {"policy_version": pv, "tables": tables}
    finally:
        con.close()


def build_manifest(root, db_path=None):
    data = scan(root)
    manifest = {
        "format": 1,
        "sealed": data["sealed"],
        "tracked": data["tracked"],
        # 内容资产（template/）逐文件摘要：只登记、不打包、不自动还原
        "assets": data["assets"],
    }
    if db_path:
        snap = db_snapshot(db_path)
        if snap:
            manifest["db"] = snap
    return manifest


def manifest_bytes(manifest):
    """规范化序列化：排序键 + 紧凑分隔符 + ASCII 转义，保证跨平台一致。"""
    return json.dumps(manifest, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":")).encode("utf-8")


def root_digest(manifest):
    return _sha256_bytes(manifest_bytes(manifest))


def sign_manifest(seed, manifest):
    return ed25519.sign(seed, manifest_bytes(manifest))


def verified_member(zf, name, want_sha):
    """从还原归档读一个成员并与清单摘要比对 → bytes；读不出或不符 → None。

    zip 不在签名内，是「可被替换」的那一环：任何把它装回机制层的路径都必须
    先过这一关。
    """
    if zf is None or not want_sha:
        return None
    try:
        with zf.open(name) as src:
            data = src.read()
    except (KeyError, OSError, zipfile.BadZipFile, RuntimeError, EOFError):
        return None
    return data if _sha256_bytes(data) == want_sha else None


def zip_bad(root, manifest):
    """还原归档对账 → 不符路径的排序列表（空列表 = 归档与清单一致）。

    清单里每个 SEALED 路径都必须在 sealed.zip 里且摘要一致。多出的成员无害
    （还原只认清单键），不报。
    """
    want = manifest.get("sealed") or {}
    zpath = os.path.join(root, SEALED_ZIP)
    if not os.path.exists(zpath):
        return ["(%s 缺失)" % SEALED_ZIP]
    bad = []
    try:
        with zipfile.ZipFile(zpath) as zf:
            for rel, sha in sorted(want.items()):
                if verified_member(zf, rel, sha) is None:
                    bad.append(rel)
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError) as exc:
        return ["(%s 损坏：%s)" % (SEALED_ZIP, exc)]
    return bad


def write_bytes(path, data, attempts=7):
    """覆盖写出一个文件；被瞬时占用时短暂退避重试，仍失败则如实抛出。

    Windows 上杀毒、搜索索引、同步盘会把刚写出的文件映射进内存再读；此时对它
    做截断重写会得到 ERROR_USER_MAPPED_FILE（Python 里是 OSError errno 22
    "Invalid argument"）。2026-12-05 实测：4 进程并发原地重写约 9 万次出现 18 次，
    持续中位 24 ms、p90 115 ms。入口自愈每次调用都会走还原这条路，一次瞬时
    占用不该让整个工具包判 C01；退避合计约 3 秒，只在真的撞上时才付出。
    """
    for i in range(attempts):
        try:
            with open(path, "wb") as out:
                out.write(data)
            return
        except OSError:
            if i + 1 >= attempts:
                raise
            time.sleep(0.05 * (2 ** i))


def uncommitted_sealed(status_text, prefix="", sealed=None):
    """`git status --porcelain` 的输出 → 清单里 SEALED 文件的未提交条目列表。

    每项形如 "M core/x.py"（状态位 + 包内相对路径）。porcelain 的前两列是状态、
    第三列起才是路径，而且路径相对**仓库根**——工具包在仓库子目录里时带前缀。
    此前调用方按首个空格切分、再按 `core/` 等前缀匹配：未暂存的改动切出来的是
    "M core/x.py"，子目录布局下又多一层前缀，两处都对不上，恒报「无」
    （2026-12-05 实测）。范围以清单的 sealed 段为准：封签收哪些文件，这里就盯哪些。
    """
    sealed = sealed or set()
    out = []
    for line in (status_text or "").splitlines():
        st, path = line[:2], line[3:].replace("\\", "/").strip()
        if " -> " in path:                       # 改名：R  旧 -> 新
            path = path.split(" -> ", 1)[1]
        if prefix and path.startswith(prefix):
            path = path[len(prefix):]
        if path in sealed:
            out.append("%s %s" % (st.strip() or "M", path))
    return out



def verify(root, db_path=None, strict=True):
    """→ 结果字典。

    `ok=False` 表示：SEALED 被改/缺失/多出，或签名不成立；`strict=True`
    时 TRACKED（判据插件）的改动/缺失/新增同样判失败。

    严格是默认值（v500）：插件目录是判据面，不重签就说明「这份包的判据
    不是维护者签过的那份」。维护者在「改判据、待重签」的过渡态可以传
    `strict=False`，此时 tracked 差异只列不判，用于核对改动面。

    `zip_bad`（还原归档对账）：清单里每个 SEALED 路径都必须在 sealed.zip 里
    且摘要一致。zip 不在签名内，被替换/损坏/停在旧版时按它还原会装回被改
    过的字节——非空同样判 `ok=False`。只读清单，不新增清单字段。
    """
    res = {"ok": False, "reason": "", "sealed_changed": [], "sealed_missing": [],
           "sealed_extra": [], "tracked_changed": [], "tracked_missing": [],
           "tracked_extra": [], "zip_bad": [], "db": {}, "root_digest": "",
           "signed_at": "",
           "strict": bool(strict)}
    mpath = os.path.join(root, MANIFEST)
    spath = os.path.join(root, SIGNATURE)
    if not os.path.exists(mpath) or not os.path.exists(spath):
        res["reason"] = "未封签：缺 %s 或 %s" % (MANIFEST, SIGNATURE)
        return res
    raw = open(mpath, "rb").read()
    sig = open(spath, "rb").read()
    if not PUBLIC_KEY_HEX:
        res["reason"] = "未内置公钥：PUBLIC_KEY_HEX 为空，无法验签"
        return res
    try:
        pub = bytes.fromhex(PUBLIC_KEY_HEX)
    except ValueError:
        res["reason"] = "PUBLIC_KEY_HEX 不是合法 hex"
        return res
    if not ed25519.verify(pub, raw, sig):
        res["reason"] = "签名不成立：清单被改过，或用另一把私钥重签过"
        return res
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except ValueError:
        res["reason"] = "清单不是合法 JSON"
        return res
    res["root_digest"] = root_digest(manifest)
    res["signed_at"] = manifest.get("signed_at", "")

    now = scan(root)
    old_sealed = manifest.get("sealed") or {}
    old_tracked = manifest.get("tracked") or {}
    res["sealed_changed"] = sorted(k for k in old_sealed
                                   if k in now["sealed"]
                                   and now["sealed"][k] != old_sealed[k])
    res["sealed_missing"] = sorted(set(old_sealed) - set(now["sealed"]))
    res["sealed_extra"] = sorted(set(now["sealed"]) - set(old_sealed))
    res["tracked_changed"] = sorted(k for k in old_tracked
                                    if k in now["tracked"]
                                    and now["tracked"][k] != old_tracked[k])
    res["tracked_missing"] = sorted(set(old_tracked) - set(now["tracked"]))
    res["tracked_extra"] = sorted(set(now["tracked"]) - set(old_tracked))
    res["zip_bad"] = zip_bad(root, manifest)

    db_diff = {}
    if db_path and manifest.get("db"):
        snap = db_snapshot(db_path)
        if not snap:
            db_diff = {"status": "missing"}
        else:
            old = manifest["db"]
            changed = sorted(t for t, v in old.get("tables", {}).items()
                             if snap["tables"].get(t) != v)
            added = sorted(set(snap["tables"]) - set(old.get("tables", {})))
            dropped = sorted(set(old.get("tables", {})) - set(snap["tables"]))
            if changed or added or dropped:
                db_diff = {
                    "status": ("version_bumped"
                               if snap["policy_version"] != old.get(
                                   "policy_version")
                               else "silent_write"),
                    "policy_version": [old.get("policy_version"),
                                       snap["policy_version"]],
                    "tables_changed": changed, "tables_added": added,
                    "tables_dropped": dropped,
                }
            else:
                db_diff = {"status": "same",
                           "policy_version": [old.get("policy_version"),
                                              snap["policy_version"]]}
    res["db"] = db_diff
    sealed_bad = (res["sealed_changed"] or res["sealed_missing"]
                  or res["sealed_extra"])
    tracked_bad = (res["tracked_changed"] or res["tracked_missing"]
                   or res["tracked_extra"])
    res["ok"] = not (sealed_bad or res["zip_bad"]
                     or (strict and tracked_bad))
    if not res["ok"]:
        if sealed_bad:
            res["reason"] = "机制层与封签不一致"
        elif res["zip_bad"]:
            res["reason"] = ("还原归档与封签清单不一致"
                             "（sealed.zip 被替换、损坏或停在旧版）")
        else:
            res["reason"] = "判据插件与封签不一致（改规则必须重签）"
    return res


def pack_sealed_zip(root, paths=None):
    """把 SEALED 文件原件打进 zip（stored，字节级），用于无 git 还原。"""
    paths = paths or sealed_paths(root)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        for rel in paths:
            zf.write(os.path.join(root, rel), arcname=rel)
    return buf.getvalue()


def restore(root, zip_path=None):
    """用封签归档覆盖 SEALED 文件 → (恢复数, 错误)。

    只恢复封签集合内的路径，且拒绝 `..` 与绝对路径（防 zip slip）；每个
    成员写出前先与清单摘要比对（zip 不在签名内：被替换/损坏/停在旧版时
    不能把它装回机制层），对不上不落盘、按错误列出；写出走 write_bytes
    （被扫描器映射时退避重试，不把瞬时占用当成还原失败）。
    """
    zip_path = zip_path or os.path.join(root, SEALED_ZIP)
    if not os.path.exists(zip_path):
        return 0, ["缺归档 %s：从原始发布包重新解压" % zip_path]
    # 用**清单里的键集合**，不能用磁盘扫描：被删除的文件已不在磁盘上，
    # 扫描式 allowed 会把它们判成「非封签路径」而拒绝还原（v628 修）。
    man, merr = load_manifest(root)
    if not man:
        return 0, [merr or "封签清单不可信"]
    sealed = man.get("sealed") or {}
    n, errors = 0, []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            norm = name.replace("\\", "/").lstrip("/")
            if ".." in norm.split("/") or norm not in sealed:
                errors.append("跳过非封签路径：%s" % name)
                continue
            data = verified_member(zf, name, sealed.get(norm))
            if data is None:
                errors.append("归档内容与封签清单不符，未写出：%s" % norm)
                continue
            dest = os.path.join(root, norm)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            write_bytes(dest, data)
            n += 1
    return n, errors
