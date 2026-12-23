# -*- coding: utf-8 -*-
"""core/pack.py — 打包与分发（内容包 + 工具包）。

打包是文件系统作业：不建 PackageView、不跑内容机检，只做打包器自身的
结构/安全门禁（kind/slug 唯一性、48 语文件完整、私钥硬闸、路径安全、体积上限）。
48 语完整性按**实际文件**核对（`content/<lang>/<slug>.mdx` 存在且非空），
不采信 `submission.json.locales` 的声明；内容机检仍由编写人在打包前用
`check <单篇路径>` 自行完成，不在 pack 环节重复执行。

半成品跳过、kind/slug 唯一性、48 语完整、双包落 <投稿目录>/dist/、固定 ZipInfo 可重现、
拒绝静默覆盖。dist/ 产物区口径：工具包与全文档包各保留最近 KEEP_ZIPS(=5) 份，
**其余任何 zip（单篇单包、历史命名）每轮打包清除**，按磁盘 mtime 判新旧；
manifest.json 与非 zip 文件不动。工具包里的 DB 是 VACUUM INTO 出来的净化
单文件快照（无 -wal/-shm），manifest.json 记录双包 sha256 与策略版本。

对账三件套（REG397 两次打包事故后定型，2026-12-13）：
  · pack-ledger.jsonl —— 打包动作台账，只追加不轮换；
  · INDEX.jsonl —— 交付产物索引（包名/sha/体积/slug 清单/基线 commit），只追加；
  · rN 编号以 ledger 历史为准单向递增，清场轮换不回收编号；空包
    （0 条目或 <5KB）在写 manifest/台账之前硬失败，包体归档留证。

零批量删除原则：逐条 copytree 到 staging 时**不把整库拼成一个"包"读**（否则
整库超过单包 60 MB 上限就永远打不出包），也不反复清空 staging——单轮删除量
会越过平台批量删除阈值，导致半包。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import zlib
import zipfile

from core import tmp_root as _tmp_root
from core import pkgio as _pkgio
from core.consts import LOCALES
from core.model import Context
from core.pkgio import pack_package

SOURCES = [("insights", "work", "insight"),
           ("regulations", "work", "regulation")]
ZIP_TS = (2020, 1, 1, 0, 0, 0)
KIT_EXCLUDE_DIRS = {"__pycache__", ".staging", "tmp"}
KIT_EXCLUDE_EXT = {".pyc", ".pyo", ".zip"}
KEEP_ZIPS = 5          # dist/：工具包与全文档包各留 5 份，其余 zip 每轮清除
# 2026-12-23 拆分口径：单 zip 超 100MB 交付方传输/上传吃力——全文档包按
# 条目边界拆成多个 <100MB 的 part 包，同批放一个子目录，轮转时子目录与
# 单 zip 共同计数（目录算 1 份）。95MB 是分组目标（zip 结构开销留 5MB）；
# 100MB 是实测硬闸（超限即失败，不静默交付超标包）。
PART_LIMIT_BYTES = 100 * 1024 * 1024
PART_TARGET_BYTES = 95 * 1024 * 1024

# 分发包必须自带封签四件 + 配置白名单：接收方没有 .keys 也要能验真伪。
# （旧口径 data/ 只收 glossary.db，导致分发包「无封签可验」——2026-11-16 修）
KIT_DATA_KEEP = {
    "data/glossary.db",
    "data/integrity.json",
    "data/integrity.sig",
    "data/sealed.zip",
    "data/trust_anchor.txt",
    # 规则注册表：接收方要靠它校验插件指纹，缺了等于「白名单无从比对」
    "data/rules_registry.json",
}
# 私钥类材料硬闸：命中即拒绝打包（不静默跳过，避免「以为没打进去」）
KIT_SECRET_DIRS = {".keys"}
KIT_SECRET_SUFFIX = (".key", ".pem", ".p12", ".pfx")
KIT_ZIP_PREFIX = "submission-kit-"
PACK_ZIP_RE = r"^submission-\d{8}-r\d+\.zip$"
# 拆分形态（2026-12-23）：同批 part 包 submission-YYYYMMDD-rN-partK.zip
# 全部放在子目录 submission-YYYYMMDD-rN/ 下；目录与单 zip 在轮转里算同类。
PACK_PART_ZIP_RE = r"^submission-\d{8}-r\d+-part\d+\.zip$"
PACK_DIR_RE = r"^submission-\d{8}-r\d+$"


def _zip_write(zf, fp, arc):
    """固定时间/属性 → 相同输入必得相同字节。"""
    zi = zipfile.ZipInfo(arc, date_time=ZIP_TS)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = 0
    zi.external_attr = 0o644 << 16
    with open(fp, "rb") as fh:
        zf.writestr(zi, fh.read())


def _sha(fp):
    h = hashlib.sha256()
    with open(fp, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------- git 绑定与内容台账
# FEEDBACK 2026-12 回流：dist/ 曾发生同名覆盖事故（REG297 被 REG355 覆盖后
# 从 dist 消失），同名覆盖检查（v2.48）只防「写盘时覆盖」，不回答「这个包
# 是从哪个提交打出来的」。打包是交付行为：manifest 绑定 HEAD commit 与每
# 条目的 last_commit/dirty/content_sha256，pack-ledger.jsonl 逐笔累积，让
# 「哪天、哪个提交、打出了哪个 sha 的包」永远可对账。

def _git(repo_root, *args):
    """git -C <repo_root> <args> → stdout（失败/非 git 仓库返回 None）。"""
    try:
        p = subprocess.run(["git", "-C", repo_root] + list(args),
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60,
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def git_state(repo_root, rels):
    """→ (head 行, {rel: last_commit}, dirty 路径集合)；非 git 仓库 head=None。

    head 形如「<full-hash> <subject>」；last_commit 是**触及该条目路径**的
    最近一次提交（`git log -1 -- <rel>`，路径未入库时为 None）；dirty 取自
    一次全仓 `git status --porcelain`（含未跟踪新文件）。
    """
    head = _git(repo_root, "log", "-1", "--format=%H %s")
    if head is None:
        return None, {}, set()
    dirty = set()
    out = _git(repo_root, "status", "--porcelain")
    for line in (out or "").splitlines():
        p = line[3:].strip().strip('"') if len(line) > 3 else ""
        if p:
            dirty.add(p.replace("\\", "/").split(" -> ")[-1])
    lasts = {}
    for rel in rels:
        # git log 对不存在的 pathspec 返回空串（exit 0），收敛成 None
        lasts[rel] = _git(repo_root, "log", "-1", "--format=%H", "--",
                          rel) or None
    return head, lasts, dirty


def dir_sha256(base):
    """目录内容哈希：相对路径 + 逐文件 sha256 按 sorted 顺序串接后再哈希。

    「包内文件哈希」按条目计——两个包的条目哈希一致即内容逐字节一致，
    与 zip 整包 sha256（还受打包顺序/条目集影响）互为补充。
    """
    h = hashlib.sha256()
    for root, dirs, files in os.walk(base):
        dirs.sort()
        for fn in sorted(files):
            fp = os.path.join(root, fn)
            rel = os.path.relpath(fp, base).replace(os.sep, "/")
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            h.update(_sha(fp).encode("ascii"))
            h.update(b"\n")
    return h.hexdigest()


def append_ledger(out_dir, rec):
    """pack-ledger.jsonl 追加一笔；返回当前总笔数（含本笔）。"""
    fp = os.path.join(out_dir, "pack-ledger.jsonl")
    n = 0
    if os.path.isfile(fp):
        with open(fp, encoding="utf-8") as fh:
            for n, _ in enumerate(fh, 1):
                pass
    with open(fp, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return n + 1


def append_index(out_dir, rec):
    """dist/INDEX.jsonl 追加一笔只追加不可变交付索引（REG397 诉求）。

    pack-ledger 记的是「打包动作」，INDEX 记的是「交付产物本身」：包名、
    sha256、体积、条目 slug 清单、基线 commit、生成时间。轮换清场把 zip
    删掉之后，这条记录仍能对账「曾经交付过什么、内容是什么」。返回总行数。
    """
    fp = os.path.join(out_dir, "INDEX.jsonl")
    n = 0
    if os.path.isfile(fp):
        with open(fp, encoding="utf-8") as fh:
            for n, _ in enumerate(fh, 1):
                pass
    with open(fp, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return n + 1


def _empty_pack_problem(zip_path):
    """空包硬闸（REG397 补记：r5 曾以 22 字节 / 0 条目入 dist 并被台账引用）。

    投稿包 0 条目或体积 <5KB 一律判空包；返回 None 表示通过，否则返回
    报错文本（调用方负责把包体归档后抛 RuntimeError）。5KB 下限对应最小
    单篇（48 语 × 每语至少 1 个 mdx + submission.json），正常成品远大于此。
    """
    try:
        with zipfile.ZipFile(zip_path) as zf:
            n = sum(1 for x in zf.namelist() if not x.endswith("/"))
    except zipfile.BadZipFile:
        return "%s 不是合法 zip（BadZipFile）" % os.path.basename(zip_path)
    size = os.path.getsize(zip_path)
    if n == 0 or size < 5 * 1024:
        return ("%s 仅 %d 字节 / %d 条目，判为空包拒绝交付"
                % (os.path.basename(zip_path), size, n))
    return None


def _now_ts():
    return datetime.datetime.now().isoformat(timespec="seconds")


def kit_version(kit_dir):
    """版本号唯一来源：DB meta.policy_version（取消 VERSION 文件）。"""
    from core import db
    return str(db.current_policy(kit_dir=kit_dir).policy_version)


def _disp_rel(p):
    """展示用相对路径；Windows 跨盘符时退回绝对路径。"""
    try:
        return os.path.relpath(p).replace(os.sep, "/")
    except ValueError:
        return os.path.abspath(p).replace(os.sep, "/")


def _reject_secret(arc):
    """私钥/证书材料硬闸：命中直接拒绝打包，绝不静默跳过。"""
    parts = arc.replace("\\", "/").split("/")
    if any(p in KIT_SECRET_DIRS for p in parts):
        raise RuntimeError(
            "拒绝打包：%s 属密钥材料（私钥只留维护者本机；"
            "接收方用包内公钥验签即可，不需要私钥）" % arc)
    if arc.lower().endswith(KIT_SECRET_SUFFIX):
        raise RuntimeError(
            "拒绝打包：%s 属密钥/证书材料（见 README「私钥与分发」）" % arc)


def kit_skip(fn, arc):
    """→ 跳过原因（None = 入包）。纯函数：自检臂据此钉死打包口径。

    规则：`data/` 只放行 KIT_DATA_KEEP（运行库 + 封签 + 配置）；其余目录
    只按扩展名与 SQLite 伴生后缀过滤。`data/sealed.zip` 是唯一允许的 .zip。
    """
    _reject_secret(arc)
    ext = os.path.splitext(fn)[1].lower()
    if arc.startswith("data/"):
        if arc not in KIT_DATA_KEEP:
            return "data 目录只收白名单产物"
        if ext in KIT_EXCLUDE_EXT and arc != "data/sealed.zip":
            return "扩展名排除"
        return None
    if ext in KIT_EXCLUDE_EXT:
        return "扩展名排除"
    if fn.endswith(("-wal", "-shm", "-journal")):
        return "SQLite 伴生文件"
    return None


class SealStale(RuntimeError):
    """封签与当前判据不一致（编写者已 rules import、维护者尚未重签）。

    工具包分发包不能带着过期封签出去；但**稿件包**不含判据代码，不应因此
    被阻塞——编写者随时导入判据后仍要能打包交稿，见 pack_all 的分级处理。
    """


class KitZipExists(RuntimeError):
    """同名同版本工具包 zip 已在 dist/（H-03 #6 回流，2026-12-16）。

    并行窗口 A 线已出 `submission-kit-v<V>-<date>.zip` 时，B 线 pack 稿件包
    被 pack_kit 的「拒绝静默覆盖」判 rc=2（--incremental 同样失败，只能
    --force），与 README「稿件包跳过工具包重出并提示」的口径不一致。
    现在：稿件包遇到同名工具包 zip 直接沿用（manifest.kit 指向现有 zip）；
    只有 `--kit-only` 或显式 `--force` 才重出/覆盖，该情形按原口径 rc=2。
    """

    def __init__(self, path):
        self.path = path
        super().__init__(
            "工具包 zip 已存在，拒绝静默覆盖：%s（如需重出请加 --force）" % path)


def _seal_gate(kit_dir):
    """出包前校验封签：带着过期封签分发，等于把「验不过」发给所有人。"""
    from core import integrity
    if not os.path.exists(os.path.join(kit_dir, integrity.MANIFEST)):
        print("[警告] 未封签：本包不具备防篡改能力"
              "（发布前请跑 python submit.py tools integrity_seal sign）")
        return
    res = integrity.verify(kit_dir)
    if not res.get("ok"):
        raise SealStale(
            "%s；先跑 python submit.py tools integrity_seal sign 再重出工具包"
            % (res.get("reason") or "封签校验失败"))


def pack_kit(kit_dir, out_dir, force=False):
    """工具包 zip：净化后的单文件 DB 快照 + 封签四件 + 可重现 ZipInfo。

    分发包口径（2026-11-16）：**带公钥与封签，绝不带私钥**——接收方解压即可
    `submit.py integrity` 验真伪；私钥留在维护者 `.keys/`，不入包、不入库。
    """
    _seal_gate(kit_dir)
    from core import db
    ver = kit_version(kit_dir)
    today = datetime.date.today().strftime("%Y%m%d")
    name = "submission-kit-v%s-%s.zip" % (ver, today)
    dest = os.path.join(out_dir, name)
    if os.path.exists(dest) and not force:
        raise KitZipExists(dest)
    # mkdtemp：建在 <tmp> 下；未指定 --tmp 抛 RuntimeError（必要参数）
    tmp = _tmp_root.mkdtemp(prefix="chk-kitdb-")
    snap = os.path.join(tmp, "glossary.db")
    try:
        build_id = db.vacuum_into(
            os.path.join(kit_dir, "data", "glossary.db"), snap)
        n = 0
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
            for base, dirs, files in os.walk(kit_dir):
                dirs[:] = sorted(d for d in dirs
                                 if d not in KIT_EXCLUDE_DIRS
                                 and d not in KIT_SECRET_DIRS
                                 and not d.startswith("."))
                for fn in sorted(files):
                    fp = os.path.join(base, fn)
                    arc = os.path.relpath(fp, kit_dir).replace(os.sep, "/")
                    if kit_skip(fn, arc):
                        continue
                    if arc == "data/glossary.db":
                        fp = snap                 # 用净化快照替换运行库
                    _zip_write(zf, fp, arc)
                    n += 1
            # 包内自检：密钥材料混入即作废（私钥永不随包分发）
            bad = [x for x in zf.namelist()
                   if ".keys/" in x or x.lower().endswith(KIT_SECRET_SUFFIX)]
        if bad:
            os.remove(dest)
            raise RuntimeError("打包自检失败：包含密钥材料 %s" % (bad[:3],))
        return {"name": name, "path": dest, "files": n,
                "bytes": os.path.getsize(dest), "version": ver,
                "build_id": build_id, "sha256": _sha(dest)}
    finally:
        _tmp_root.archive_delete(tmp, label="kit-db-snap")


def _lang_files_problem(art, slug):
    """48 语文件完整性：缺任一语向的 `<slug>.mdx` 或文件为空 → 半成品。

    只认磁盘上的实际文件，`submission.json.locales` 只是声明，不能作为放行
    依据（补语漏落盘、空文件、删语后未改元数据都会让声明与实际脱节）。
    """
    content = os.path.join(art, "content")
    missing = []
    for lg in LOCALES:
        fp = os.path.join(content, lg, slug + ".mdx")
        if not os.path.isfile(fp) or os.path.getsize(fp) == 0:
            missing.append(lg)
    if missing:
        return "48 语文件不完整（缺 %d 语：%s）" % (
            len(missing), ", ".join(missing[:8]))
    return None


def collect(repo_root, only=None, slugs=None):
    """[(kind, slug, 源路径, 问题)]：条目级问题只记录不杀全包。"""
    found, seen, problems = [], {}, {}
    for line_dir, work, kind in SOURCES:
        if only and kind != only:
            continue
        base = os.path.join(repo_root, line_dir)
        if not os.path.isdir(base):
            continue
        for entry in sorted(os.listdir(base)):
            work_kind = os.path.join(base, entry, work, kind)
            if not os.path.isdir(work_kind):
                continue
            for slug in sorted(os.listdir(work_kind)):
                art = os.path.join(work_kind, slug)
                if not os.path.isdir(art) or (slugs and slug not in slugs):
                    continue
                problem = None
                meta_fp = os.path.join(art, "submission.json")
                if not os.path.isfile(meta_fp):
                    problem = "缺 submission.json"
                else:
                    try:
                        with open(meta_fp, encoding="utf-8") as fh:
                            meta = json.load(fh)
                        if meta.get("kind") != kind:
                            problem = "kind=%r 与目录 %s/ 不一致" % (
                                meta.get("kind"), kind)
                        elif not meta.get("slug"):
                            problem = "submission.json 缺 slug 字段"
                    except (ValueError, OSError) as exc:
                        problem = "submission.json 无法解析（%s）" % exc
                if not problem:
                    problem = _lang_files_problem(art, slug)
                if problem:
                    problems[slug] = problem
                elif slug in seen:
                    problem = "slug 重复（%s 与 %s）" % (seen[slug], art)
                    problems[slug] = problem
                else:
                    seen[slug] = art
                found.append((kind, slug, art, problem))
    return found, problems


def validate_root(root):
    """校验 pack 的 --root 是不是投稿目录（防产物落到错误位置）。

    投稿目录 = 其下直接有 `insights/` 和/或 `regulations/`。产物写 `<root>/dist/`，
    所以传错目录会在那个错误目录里凭空生成一个 dist/（2026-11-18 曾在仓库根
    留下 v461–v509 的残留，只靠 .gitignore 兜底，入口没有任何提示）。

    返回 `(ok, message)`：ok 为 True 时 message 为空；否则 message 是可直接
    展示给调用者的修复指引。三种反例各有针对性提示：
      * 传了项目根（其下 `submission/` 才是投稿目录）→ 指出应传 --root=<root>/submission；
      * 空目录 / 别的目录（无 insights 也无 regulations）→ 指出投稿目录的判据；
      * 路径不存在 / 不是目录 → 原样说明。

    只做路径判定，不写盘、不依赖 core 之外任何模块，便于自检臂直接单测。
    """
    if not root or not os.path.isdir(root):
        return False, "--root 不存在或不是目录：%s" % _disp_rel(root or "<空>")
    has_insights = os.path.isdir(os.path.join(root, "insights"))
    has_regs = os.path.isdir(os.path.join(root, "regulations"))
    if has_insights or has_regs:
        return True, ""
    # 传了项目根：submission/ 下才是两线目录，精确指出应传的路径
    inner = os.path.join(root, "submission")
    if (os.path.isdir(os.path.join(inner, "insights"))
            or os.path.isdir(os.path.join(inner, "regulations"))):
        return False, (
            "--root 指向的是项目根（产物会写到 %s）。本工具的 --root 是投稿目录，"
            "其下直接含 insights/ 与 regulations/。请改传：--root=%s"
            % (_disp_rel(os.path.join(root, "dist")), _disp_rel(inner)))
    return False, (
        "--root 不是投稿目录：%s 下既没有 insights/ 也没有 regulations/。\n"
        "  产物会写到 <root>/dist/，传错会在错误位置凭空生成 dist/。"
        "请指向含 insights/ 或 regulations/ 的投稿目录（通常是 <项目根>/submission）。"
        % _disp_rel(root))


def _used_pack_seq(out_dir, today):
    """同日全文档包已用过的 rN 号集合（REG397 补记：清场不得回收编号）。

    旧实现只看 dist/ 现存文件——清场轮换删掉 r1 后 next_zip_name 又从 r1
    生成，出现「同名 r1 但内容不同」的编号复用。pack-ledger.jsonl 只追加
    不轮换，是编号的完整历史；dist/ 现存文件作补充（手工 --out 落盘、
    ledger 缺笔时的兜底）。返回该日期已占用的 rN 整数集合。
    """
    used = set()
    ledger = os.path.join(out_dir, "pack-ledger.jsonl")
    if os.path.isfile(ledger):
        with open(ledger, encoding="utf-8") as fh:
            for line in fh:
                # 兼容拆分形态 submission-YYYYMMDD-rN-partK.zip（同批多笔
                # 同 rN，set 去重后仍只占一个号）
                m = re.search(r"submission-(\d{8})-r(\d+)(?:-part\d+)?\.zip",
                              line)
                if m and m.group(1) == today:
                    used.add(int(m.group(2)))
    if os.path.isdir(out_dir):
        pat = re.compile(r"^submission-%s-r(\d+)(?:-part\d+)?\.zip$" % today)
        pat_dir = re.compile(r"^submission-%s-r(\d+)$" % today)
        for fn in os.listdir(out_dir):
            m = pat.match(fn) or pat_dir.match(fn)
            if m:
                used.add(int(m.group(1)))
    return used


def next_zip_name(out_dir):
    today = datetime.date.today().strftime("%Y%m%d")
    used = _used_pack_seq(out_dir, today)
    n = 1
    while n in used:
        n += 1
    return "submission-%s-r%d.zip" % (today, n)


def _dir_zip_estimate(dirpath):
    """条目目录 → 预计占用的 zip 字节（deflate 逐文件实测 + 每文件开销）。

    与 pkgio.pack_package 同口径：level 6 deflate 每文件独立流（输出确定），
    开销按 local header(30)+文件名×2(central+local)+central entry(46)≈200B
    估。分组阈值 95MB 留 5MB 余量，万级文件的估差 <1MB，实测不会触 100MB。
    """
    total = 0
    for root, dirs, names in os.walk(dirpath):
        for n in sorted(names):
            fp = os.path.join(root, n)
            rel = os.path.relpath(fp, dirpath).replace(os.sep, "/")
            if _pkgio._is_junk(rel) or os.path.islink(fp):
                continue
            try:
                data = open(fp, "rb").read()
            except OSError:
                continue
            total += len(zlib.compress(data, 6)) + 200 + len(rel.encode("utf-8"))
    return total


def _split_groups(packed, sizes, target=PART_TARGET_BYTES):
    """按条目边界贪心分组：累计估算超 target 即开新组。

    packed 顺序即进包顺序（insight 前 regulation 后，collect 决定）；分组
    不重排条目，只切边界。返回 [[(kind, slug, art), ...], ...]。单条目超过
    target 时独立成组（当前库最大条目 7.4MB，不触发；真触发时由 100MB 硬
    闸在打包后兜底报错，不静默交付超标包）。
    """
    groups, cur, cur_bytes = [], [], 0
    for item in packed:
        b = sizes[(item[0], item[1])]
        if cur and cur_bytes + b > target:
            groups.append(cur)
            cur, cur_bytes = [], 0
        cur.append(item)
        cur_bytes += b
    if cur:
        groups.append(cur)
    return groups


def rotate_zips(out_dir, keep_kit=KEEP_ZIPS, keep_pack=KEEP_ZIPS, say=None):
    """dist/ 产物区清场：目录里**只允许**两类 zip 各 keep 份 + manifest.json。

    2026-11-12 用户两次收紧后的最终口径：
      * 工具包 `submission-kit-*.zip` —— 留 mtime 最新 keep_kit 份；
      * 全文档包 —— 留最新 keep_pack 份；计数单位两类并存（2026-12-23 拆分）：
          单 zip `submission-YYYYMMDD-rN.zip`
          拆分批目录 `submission-YYYYMMDD-rN/`（批内 part*.zip 整体算 1 份）
      * **其余一切条目一律清除**：单篇单包、旧命名 `submission-<SLUG>-48langs.zip`、
        `--out` 自定义名（哪怕是刚写出的）、非 zip 文件、以及 `.staging` 等目录。
        `--out` 自定义名不在白名单：要留就自己另存到 dist/ 之外。
      * 唯一豁免：`manifest.json`（当前交付记录）、`pack-ledger.jsonl`
        （逐笔打包台账——台账只追加不轮换，删了等于销毁交付对账证据）
        与 `INDEX.jsonl`（只追加不可变交付索引，REG397 诉求）。

    排序按磁盘 mtime（zip 内部时间戳是固定值，不能当新旧依据）。删除走
    `archive_delete` 归档到 `<tmp>/待删除/`，可回溯。返回被移除的条目名列表。
    """
    kits, packs, stale = [], [], []
    for fn in sorted(os.listdir(out_dir)):
        if fn in ("manifest.json", "pack-ledger.jsonl", "INDEX.jsonl"):
            continue
        fp = os.path.join(out_dir, fn)
        if os.path.isdir(fp):
            # 拆分批目录算 1 份打包；mtime 取目录与其内 part 最新者——
            # 追加 part 会刷新目录 mtime，但防口径外的手工改动误判新旧。
            if re.match(PACK_DIR_RE, fn):
                mt = os.path.getmtime(fp)
                for sub in os.listdir(fp):
                    sm = os.path.getmtime(os.path.join(fp, sub))
                    if sm > mt:
                        mt = sm
                packs.append((mt, fn, fp))
            else:
                stale.append((0.0, fn, fp))
            continue
        item = (os.path.getmtime(fp), fn, fp)
        if fn.startswith(KIT_ZIP_PREFIX) and fn.endswith(".zip"):
            kits.append(item)
        elif re.match(PACK_ZIP_RE, fn) or re.match(PACK_PART_ZIP_RE, fn):
            # 单 zip 与散落的 part 都按 1 份计（part 正常在批目录内，
            # dist 根出现散 part 视为单份收留，避免误清交付物）
            packs.append(item)
        else:
            stale.append(item)
    removed = []
    for group, keep in ((packs, keep_pack), (kits, keep_kit)):
        group.sort(reverse=True)          # mtime 新者在前
        for _, fn, fp in group[keep:]:
            _tmp_root.archive_delete(fp, label="dist-rotation")
            removed.append(fn)
    for _, fn, fp in sorted(stale, reverse=True):
        _tmp_root.archive_delete(fp, label="dist-stale")
        removed.append(fn)
    if removed and say:
        for fn in removed:
            say("[pack] dist/ 清场：%s" % fn)
        say("[pack] dist/ 口径：工具包 %d 份 + 全文档包 %d 份 + manifest.json，"
            "其余条目不留" % (keep_kit, keep_pack))
    return removed


def _existing_kit_record(path, out_dir):
    """沿用 dist/ 里已有的同名工具包 zip（H-03 #6 回流）。

    manifest.kit 的字段与 pack_kit 返回同形：sha256/bytes/files 现算自现有
    zip；version 从文件名 `submission-kit-v<V>-<YYYYMMDD>.zip` 取；build_id
    是打包产物（不参与校验），上一轮 manifest.kit 同名则续用，否则置空。
    现有文件读不成 zip 时不静默沿用（会发出坏的工具包记录），直接报错提示
    核对或 `--force` 重出。
    """
    name = os.path.basename(path)
    m = re.match(r"^submission-kit-v(.+)-\d{8}\.zip$", name)
    version = m.group(1) if m else ""
    try:
        with zipfile.ZipFile(path) as zf:
            files = len([n for n in zf.namelist() if not n.endswith("/")])
    except (OSError, zipfile.BadZipFile) as exc:
        raise RuntimeError(
            "现有工具包 zip 无法读取（%s）：%s；请核对文件，或 `--force` 重出"
            % (exc, path))
    prev_kit = (_read_manifest(out_dir) or {}).get("kit") or {}
    build_id = prev_kit.get("build_id") if prev_kit.get("name") == name else ""
    return {"name": name, "path": path, "files": files,
            "bytes": os.path.getsize(path), "version": version,
            "build_id": build_id, "sha256": _sha(path)}


def pack_all(repo_root, kit_dir, only=None, slugs=None, strict=False,
             out=None, kit_only=False, incremental=False, force=False,
             quiet=False):
    """返回 manifest dict；失败抛 RuntimeError。"""
    from core import db
    # 2026-11-07 投稿目录定稿：repo_root 即投稿目录（其下 insights/、regulations/
    # 是内容，dist/ 是本命令的产物区），不再写 <root>/submission/。
    # 执行层再校验一次：即使有人绕过 cmd_pack 直接调用，也不会在错误位置建 dist/。
    ok, why = validate_root(repo_root)
    if not ok:
        raise RuntimeError("[pack] %s" % why)
    out_dir = os.path.join(repo_root, "dist")
    # staging：中间过程产物，一律 <tmp>/pack-staging（2026-11-09 用户
    # 指令：未指定 --tmp 报错，与其他必要参数一致）。
    staging = _tmp_root.tmp_path("pack-staging")
    os.makedirs(out_dir, exist_ok=True)
    pol = db.current_policy(kit_dir=kit_dir)
    ctx = Context(kit_dir=kit_dir, policy=pol, rules_filter=None)
    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))

    # 封签分级（2026-11-19 用户指令：编写者发现问题随时导入，不等维护者统一）：
    #   · --kit-only = 出工具包分发包 → 封签必须一致，否则接收方验不过，直接拒绝；
    #   · 出稿件包 → 判据代码不随稿件包分发，封签过期不该阻塞交稿。跳过工具包
    #     重出（dist/ 里已有版本原样保留），只出全文档包；manifest 的 kit 字段
    #     续用上一轮记录，并在 stderr 说清「维护者重签后再 --kit-only 重出」。
    kit = None
    try:
        kit = pack_kit(kit_dir, out_dir, force=force)
        say("[pack] 工具包 %s（%d 文件，%.2f MB，策略版本 v%s）"
            % (_disp_rel(kit["path"]), kit["files"],
               kit["bytes"] / 1048576.0, kit["version"]))
    except KitZipExists as exc:
        # H-03 #6 回流：稿件包遇同名同版本工具包 zip 直接沿用，不重出、不阻断；
        # 只有 `--kit-only`（或显式 --force 走了重出分支）才按原口径拒绝。
        if kit_only:
            raise
        kit = _existing_kit_record(exc.path, out_dir)
        say("[pack] 工具包 zip 已存在（同版本同日）：%s——本次沿用现有文件不再重出；"
            "稿件包照常产出；如需重出工具包请 `--kit-only --force`。"
            % _disp_rel(kit["path"]))
    except SealStale as exc:
        if kit_only:
            raise
        say("[pack] 封签与当前判据不一致：%s" % exc)
        say("[pack] 稿件包不含判据代码，本次照常出稿；工具包保持 dist/ 现有版本，"
            "维护者重签后再 `pack --kit-only` 重出。")
    prev_man = _read_manifest(out_dir)
    if kit is not None:
        kit_rec = {k: kit[k] for k in ("name", "sha256", "files",
                                       "bytes", "build_id", "version")}
    else:
        kit_rec = (prev_man or {}).get("kit")
        if kit_rec:
            say("[pack] manifest 续用上一轮工具包记录：%s"
                % kit_rec.get("name"))
    man = {"generated": datetime.date.today().isoformat(),
           "policy_version": pol.policy_version,
           "schema_version": pol.schema_version,
           "applied_cs": pol.applied_cs,
           "kit": kit_rec,
           "checker_sha256": _sha(os.path.join(kit_dir, "submit.py")),
           "submission": None, "skipped": [], "entries": []}
    # 打包基线 commit：manifest/台账都绑定它（非 git 仓库时为 None，不阻断）
    head, _lasts, _dirty = git_state(repo_root, [])
    man["head_commit"] = None
    if head:
        hc, _, subj = head.partition(" ")
        man["head_commit"] = {"commit": hc, "subject": subj}
        say("[pack] 打包基线 commit：%s（%s）" % (hc[:10], subj[:64]))
    if kit_only:
        say("[pack] --kit-only：跳过投稿打包")
        rotate_zips(out_dir, say=say)
        # 2026-11-14：保留上一轮的全文档包记录。此前 --kit-only 一律把
        # submission 置 None、entries 清空，dist/manifest.json 从「双包记录」
        # 退化成「只有工具包」，逼得打包后手工 `git show` 上一版再把两个
        # 字段贴回来（长期做法，容易漏）。这里只更新工具包字段，全文档包
        # 记录原样续用；但那几个 zip 必须仍在 dist/ 里，否则如实置空。
        prev = _read_manifest(out_dir)
        if prev:
            old = prev.get("submission")
            if old and old.get("name"):
                # 拆分形态（2026-12-23）：name 可能是批目录名（无 .zip），
                # isfile/isdir 双判，目录在即续用
                p = os.path.join(out_dir, old["name"])
                if os.path.isfile(p) or os.path.isdir(p):
                    man["submission"] = old
                    man["entries"] = prev.get("entries") or []
                    man["skipped"] = prev.get("skipped") or []
                    say("[pack] manifest 续用上一轮全文档包记录：%s（%d 条目）"
                        % (old["name"], len(man["entries"])))
                else:
                    say("[pack] 上一轮全文档包 %s 已不在 dist/，manifest 置空"
                        % old["name"])
        _write_manifest(out_dir, man)
        rec = {"ts": _now_ts(), "kind": "kit-only",
               "kit": (man.get("kit") or {}).get("name"),
               "head_commit": (man.get("head_commit") or {}).get("commit"),
               "policy_version": man["policy_version"]}
        n = append_ledger(out_dir, rec)
        say("[pack] pack-ledger 已记录第 %d 笔（kit-only）" % n)
        return man

    plan, problems = collect(repo_root, only, set(slugs) if slugs else None)
    if not plan:
        hint = ""
        if slugs:
            # db-write-2 REG397：--slug 漏词缀只回「没有可打包的成品」，
            # 编写者得去翻目录。0 命中时列出相近 slug 供选。
            all_slugs = sorted(s for _, s, _, _ in collect(repo_root, None, None))
            near = []
            for want in sorted(slugs):
                cand = difflib.get_close_matches(want, all_slugs, n=3, cutoff=0.4)
                if cand:
                    near.append("%s → %s" % (want, ", ".join(cand)))
            if near:
                hint = "；相近 slug：%s" % "; ".join(near)
        raise RuntimeError("没有可打包的成品（当前过滤：%s）%s"
                           % (slugs or only or "无", hint))
    packed = []
    for kind, slug, art, problem in plan:
        rel = os.path.relpath(art, repo_root)
        if problem:
            if strict:
                raise RuntimeError("%s：%s（--strict 遇错即停）" % (slug, problem))
            say("[pack] 跳过 %-10s %-52s <- %s（%s）"
                % (kind, slug, rel, problem))
            man["skipped"].append({"slug": slug, "reason": problem})
            continue
        # 内容机检不在打包环节执行：由编写人在打包前用 check <单篇路径> 自行完成。
        # pack 只做打包器自身的结构/安全门禁（problem 分支：kind/slug 唯一性、
        # 私钥硬闸、路径安全），不再因内容 error 跳过条目。
        packed.append((kind, slug, art))
        man["entries"].append({"kind": kind, "slug": slug, "source": rel})
        say("[pack] 收入 %-10s %-52s <- %s" % (kind, slug, rel))
    if not packed:
        raise RuntimeError("所有候选条目均未通过预检，没有可打包的成品")

    # 条目级台账：last_commit（最近触及该条目的提交）/ dirty（工作区是否有
    # 未提交改动）/ content_sha256（条目目录内容哈希）。打包即交付，交付
    # 必须能对账到「哪个提交、内容是什么、有没有未提交尾巴」。
    rels = [e["source"].replace(os.sep, "/") for e in man["entries"]]
    _, lasts, dirtyset = git_state(repo_root, rels)
    for e in man["entries"]:
        reln = e["source"].replace(os.sep, "/")
        e["content_sha256"] = dir_sha256(os.path.join(repo_root, e["source"]))
        e["last_commit"] = lasts.get(reln)
        e["dirty"] = (None if head is None else
                      any(d == reln or d.startswith(reln + "/")
                          for d in dirtyset))

    _tmp_root.archive_delete(staging, label="pack-staging")
    for kind, slug, art in packed:
        dest = os.path.join(staging, kind, slug)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copytree(art, dest)

    # 进包门禁：逐条目复核，**不把整库拼成一个"包"读**。
    # 60MB / 5000 文件是 S06 给「单篇投稿包 vs 站点上传接口」定的上限，
    # 套在整库合集上会让条目一多就永远打不出包——实测 3811 文件 / 82.6MB
    # 被 load_package 判「解压后总大小 60.0 MB 超过 60 MB」，pack 直接中止。
    # 内容机检（checker.check）已移出打包环节，由编写人打包前自行完成；
    # pack 只负责文件系统作业与结构门禁。

    # 拆分判定（2026-12-23）：按条目边界贪心分组（每组目标 <95MB 估算），
    # 组数 >1 时输出 submission-YYYYMMDD-rN/ 批目录 + partK 包；=1 走原
    # 单包路径（dist 根 zip，形态不变，向后兼容）。估算与 pkgio 同口径
    # （level 6 deflate 逐文件实测），实测硬闸 100MB 兜底。
    sizes = {(kind, slug): _dir_zip_estimate(os.path.join(staging, kind, slug))
             for kind, slug, _ in packed}
    groups = _split_groups(packed, sizes)
    if len(groups) > 1:
        stem = out or next_zip_name(out_dir)
        stem = re.sub(r"\.zip$", "", stem)
        # dist/ 命名口径不变：自定义 --out 会被轮换清掉，多 part 批目录
        # 同样只接受 submission-YYYYMMDD-rN 形态，写盘前直接拒绝。
        if not re.match(r"^submission-\d{8}-r\d+$", stem):
            raise RuntimeError(
                "dist/ 拆分批目录只接受 submission-YYYYMMDD-rN 命名；"
                "--out=%s 不符合口径。请省略 --out 用自动命名，或自行把"
                "成品另存到 dist/ 之外" % stem)
        batch_dir = os.path.join(out_dir, stem)
        os.makedirs(batch_dir, exist_ok=True)
        parts_meta = []
        for k, group in enumerate(groups, 1):
            part_name = "%s-part%d.zip" % (stem, k)
            part_path = os.path.join(batch_dir, part_name)
            keep = {"%s/%s" % (kind, slug) for kind, slug, _ in group}
            # 同名覆盖检查（REG297/355 教训），口径同单包路径
            if os.path.exists(part_path):
                tmp_zip = part_path + ".new"
                try:
                    pack_package(staging, tmp_zip, keep=keep)
                    if _sha(tmp_zip) == _sha(part_path):
                        os.replace(tmp_zip, part_path)
                        say("[pack] part 目标已存在但内容一致（确定性重打包），"
                            "原位重写：%s" % part_name)
                    else:
                        raise RuntimeError(
                            "dist/ 已存在同名 part 且内容不同：%s——为不覆盖"
                            "历史交付证据拒绝写盘。请改用新序号重打。"
                            % part_name)
                finally:
                    if os.path.exists(tmp_zip):
                        os.remove(tmp_zip)
            else:
                pack_package(staging, part_path, keep=keep)
            # 空包硬闸 + 100MB 实测硬闸：闸在 manifest/台账写盘之前
            bad = _empty_pack_problem(part_path)
            if bad:
                _tmp_root.archive_delete(part_path, label="pack-empty")
                raise RuntimeError("[pack] %s；请核对 collect 预检与 staging 复制"
                                   % bad)
            over = os.path.getsize(part_path) - PART_LIMIT_BYTES
            if over > 0:
                _tmp_root.archive_delete(part_path, label="pack-oversize")
                raise RuntimeError(
                    "[pack] part %s 实测 %.1f MB 超 100MB 上限（超出 %.1f MB）"
                    "——压缩估算与实测偏差超预期，请人工核对该组条目"
                    % (part_name, os.path.getsize(part_path) / 1048576.0,
                       over / 1048576.0))
            parts_meta.append({"name": part_name, "sha256": _sha(part_path),
                               "bytes": os.path.getsize(part_path)})
            say("[pack] part %d/%d %s（%.1f MB，%d 条目）"
                % (k, len(groups), part_name,
                   parts_meta[-1]["bytes"] / 1048576.0, len(group)))
        _tmp_root.archive_delete(staging, label="pack-staging")
        man["submission"] = {
            "name": stem, "dir": stem, "parts": parts_meta,
            "bytes": sum(p["bytes"] for p in parts_meta),
            "insight": sum(1 for k, _, _ in packed if k == "insight"),
            "regulation": sum(1 for k, _, _ in packed if k == "regulation")}
        zip_name = stem
        say("[pack] 投稿包 %s（%d 个 part，合计 %.1f MB，insight %d / "
            "regulation %d）"
            % (os.path.abspath(batch_dir), len(parts_meta),
               man["submission"]["bytes"] / 1048576.0,
               man["submission"]["insight"], man["submission"]["regulation"]))
    else:
        zip_name = out or next_zip_name(out_dir)
        if not zip_name.endswith(".zip"):
            zip_name += ".zip"
        # dist/ 只允许两类命名：自定义 --out 会让成品在下一行轮换里被清掉，
        # 与其留一个 manifest 指向不存在的文件，不如在写盘前直接拒绝。
        if not re.match(PACK_ZIP_RE, os.path.basename(zip_name)):
            raise RuntimeError(
                "dist/ 只接受全文档包命名 submission-YYYYMMDD-rN.zip；"
                "--out=%s 不符合口径。请省略 --out 用自动命名，或自行把成品另存到 dist/ 之外"
                % zip_name)
        zip_path = os.path.join(out_dir, zip_name)
        # v2.48 同名覆盖检查（REG297/355 教训）：dist/ 是交付物存档，同日同名
        # 静默覆盖等于销毁历史交付证据——REG297 的包曾被 REG355 同名覆盖后
        # 从 dist 消失。写盘前先打临时包比哈希：内容一致（确定性重打包）→
        # 原位重写；内容不同 → 拒绝并提示换名，多会话并发时各自对账。
        if os.path.exists(zip_path):
            tmp_zip = zip_path + ".new"
            try:
                pack_package(staging, tmp_zip)
                if _sha(tmp_zip) == _sha(zip_path):
                    os.replace(tmp_zip, zip_path)
                    say("[pack] 目标已存在但内容一致（确定性重打包），原位重写：%s"
                        % zip_name)
                else:
                    raise RuntimeError(
                        "dist/ 已存在同名产物且内容不同：%s——为不覆盖历史交付"
                        "证据拒绝写盘。请改用 --out submission-<日期>-r<新序号>.zip，"
                        "或先核对旧包确可归档。" % zip_name)
            finally:
                if os.path.exists(tmp_zip):
                    os.remove(tmp_zip)
                _tmp_root.archive_delete(staging, label="pack-staging")
        else:
            pack_package(staging, zip_path)
            _tmp_root.archive_delete(staging, label="pack-staging")
        # 空包硬闸（REG397 补记）：0 条目 / <5KB 拒绝交付，包体归档留证后硬失败。
        # 闸在 manifest/台账写盘之前——空包不得进任何对账链。
        bad = _empty_pack_problem(zip_path)
        if bad:
            _tmp_root.archive_delete(zip_path, label="pack-empty")
            raise RuntimeError("[pack] %s；请核对 collect 预检与 staging 复制" % bad)
        man["submission"] = {"name": zip_name, "sha256": _sha(zip_path),
                             "bytes": os.path.getsize(zip_path),
                             "insight": sum(1 for k, _, _ in packed if k == "insight"),
                             "regulation": sum(1 for k, _, _ in packed
                                               if k == "regulation")}
        say("[pack] 投稿包 %s（%d 字节 = %.1f MB，insight %d / regulation %d）"
            % (os.path.abspath(zip_path), man["submission"]["bytes"],
               man["submission"]["bytes"] / 1048576.0,
               man["submission"]["insight"], man["submission"]["regulation"]))
    # 单篇/部分模式（--slug）manifest 按 slug 合并（db-write-2 REG401 诉求）：
    # 此前 --slug 单篇会把 entries 全量重写成 1 条，交付方手工恢复前 manifest
    # 丢掉整库清单。口径：本次 packed 条目用新记录；上一轮其余条目 source
    # 仍在库的继承旧记录。submission 字段语义不变——始终指向最新交付包。
    if slugs:
        cur = {e["slug"] for e in man["entries"]}
        merged = list(man["entries"])
        for e in (prev_man or {}).get("entries") or []:
            if e.get("slug") not in cur and os.path.isdir(
                    os.path.join(repo_root, e.get("source", "") or "\0")):
                merged.append(e)
        man["entries"] = merged
    _write_manifest(out_dir, man)
    # 拆分形态（2026-12-23）：多 part 时 zip_sha256 无单包值——置 None，
    # 逐 part sha 记在 part_sha256 列表；zip 字段记批目录名（zip_stem）。
    sub = man["submission"]
    parts = sub.get("parts") or []
    rec = {"ts": _now_ts(), "kind": "pack", "zip": zip_name,
           "zip_sha256": sub.get("sha256"),
           "parts": len(parts),
           "part_sha256": [p["sha256"] for p in parts],
           "bytes": sub["bytes"],
           "head_commit": (man.get("head_commit") or {}).get("commit"),
           "policy_version": man["policy_version"],
           "entries": len(man["entries"]),
           "dirty_entries": sorted(e["slug"] for e in man["entries"]
                                   if e.get("dirty"))}
    n = append_ledger(out_dir, rec)
    say("[pack] pack-ledger 已记录第 %d 笔（%s，dirty %d 条）"
        % (n, zip_name, len(rec["dirty_entries"])))
    ni = append_index(out_dir, {
        "ts": rec["ts"], "name": zip_name,
        "sha256": sub.get("sha256"),
        "parts": len(parts),
        "bytes": sub["bytes"],
        "entries": sorted(e["slug"] for e in man["entries"]),
        "insight": sub["insight"],
        "regulation": sub["regulation"],
        "head_commit": rec["head_commit"],
        "policy_version": man["policy_version"]})
    say("[pack] dist/INDEX.jsonl 已记录第 %d 笔（只追加不可变索引）" % ni)
    rotate_zips(out_dir, say=say)
    say("[pack] 双包齐备 + manifest.json（dist/ 工具包与全文档包各留最新 %d 份）"
        % KEEP_ZIPS)
    return man


def _write_manifest(out_dir, man):
    with open(os.path.join(out_dir, "manifest.json"), "w",
              encoding="utf-8", newline="\n") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=2)


def _read_manifest(out_dir):
    """读上一轮 manifest；缺失/损坏一律返回 None（当作首轮，不阻断打包）。"""
    try:
        with open(os.path.join(out_dir, "manifest.json"),
                  encoding="utf-8") as fh:
            man = json.load(fh)
        return man if isinstance(man, dict) else None
    except (OSError, ValueError):
        return None


