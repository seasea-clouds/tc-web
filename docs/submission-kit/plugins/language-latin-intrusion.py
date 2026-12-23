# -*- coding: utf-8 -*-
"""P169：非拉丁脚本译语正文出现拉丁字母串（未译残迹 / 拼写混入）

REG427 人工终审实证：11 个非拉丁脚本语向里，我亲手写出的初稿混入了
拉丁字母——尼泊尔语写成「विधihरू」「सम्बन्धit भागहरू」（天城文词内嵌
拉丁），泰语写成「produk ที่ประเมิน」（整词未译）。这类缺陷词形、数字、
标点全部对齐，P36（数字近形）、P107（近形异写）、P149（分号）、P167
（同词重复）都不覆盖，只有逐语直读才发现——正是最该机检化的一族。

两族判据：
  * mixed（error）：本地脚本字符与拉丁字母直接相邻（无空白、无标点），
    如「विधihरू」「ηλεκτρικάproduk」。任何合法译稿里标准号、机构缩写、
    RoHS 都与本地脚本隔空白或标点，因此这是确定性缺陷。
  * latin_run（warning）：独立的纯小写拉丁词（≥3 字母）且不在白名单，
    如「produk」。全大写缩写（GB、SAMR、MIIT）、含数字/斜杠的标准号
    （GB/T 26572-2011）、URL 与 markdown 链接已屏蔽或自动放行。

射程（低误伤优先）：
  * 只判非拉丁脚本语向，按稿件实际主脚本自适应——正文里本地脚本字符数
    少于拉丁字母数 3 倍时视为拉丁稿（sr/az 等双语写法），整语跳过；
  * zh/ja/ko 整语跳过（汉字与拉丁混排是常态）；
  * 代码块、链接目标、图片、行内代码先遮罩；
  * 每语只报一条汇总（列前 3 处），避免全库噪音。
"""
import re
import unicodedata

def _local_letter(ch, ranges):
    # 只有本地脚本的「字母」才算相邻违规；RTL/本地标点（، ؛ ؟ 。）与数字 category 非 L*，视为分隔符
    return ord(ch) > 0x2FF and _in(ord(ch), ranges) and unicodedata.category(ch)[0] == "L"

RULE = "P169"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["ru", "uk", "be", "bg", "sr", "ar", "fa", "ur", "he", "el",
                            "hy", "ka", "hi", "ne", "bn", "ta", "si", "th"], "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-13 REG427 人工终审回流：非拉丁脚本语向的初稿混入拉丁字母"
          "（天城文词内嵌 ih/it、泰语整词 produk）此前全绿——词形正确、数字对齐、"
          "标点合规，机检无感。本条双族检测：本地脚本与拉丁字母直接相邻报 error"
          "（合法稿的标准号/缩写一律隔空白或标点，故为确定性缺陷）；独立纯小写"
          "拉丁词报 warning（多为未译整词）。按稿实际主脚本自适应，拉丁稿整语跳过，"
          "中文日文韩文不判，每语只报一条汇总。"
          "【E-06 回流 2026-12-13】族 A 的「本地脚本字符相邻」原按 Unicode 区段判定，"
          "把阿语逗号 `،`(U+060C)、分号 `؛`(U+061B)、问号 `؟`(U+061F)、乌尔都句点 `۔`(U+06D4) "
          "等落在阿拉伯区段内的标点也算作本地脚本，致 ur「Alimentos،」(RGSEAA 西班牙语官方名后接阿语逗号) "
          "误报 error。已改为只认 category=='L*' 的本地字母相邻才报，RTL/本地标点与数字视为分隔符。"
          "自检臂补 ur 负向用例（拉丁官方名+阿语逗号放行）。"
          "【REG439 回流 2026-12-15】族 B 的放行集改读策略库 `latin-allow`（205 行，"
          "学名属名/种加词、标准号片段、机构缩写小写形），硬编码只兜底基础设施词："
          "此前库里已有 allow 表、判据却只认 8 个词，el 稿合法的学名 "
          "`Listeria monocytogenes` 的种加词被报「疑似未译」。新增菌名种加词由 "
          "`glossary lexicon` 入库，判据不必再改代码。"
          "【F-06 回流 2026-12-17】族 B 再加一层「母版用词放行」：zh 母版正文里"
          "出现的孤立小写拉丁词（被引用的外语原词、西语包装词 polen、标准号片段）"
          "译语照抄是正确做法，此前被判「疑似未译」。全库实测母版含此类词形 796 个 /"
          "534 篇，本篇 18 个非拉丁脚本语向各被误报 1 处。放行集由母版正文动态生成，"
          "不写死词表；母版没有的拉丁整词仍报 warning。",
}

_RANGES = {
    "cyrillic": [(0x0400, 0x04FF)],
    "greek": [(0x0370, 0x03FF), (0x1F00, 0x1FFF)],
    "arabic": [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
    "hebrew": [(0x0590, 0x05FF), (0xFB1D, 0xFB4F)],
    "deva": [(0x0900, 0x097F)],
    "beng": [(0x0980, 0x09FF)],
    "tamil": [(0x0B80, 0x0BFF)],
    "sinh": [(0x0D80, 0x0DFF)],
    "thai": [(0x0E00, 0x0E7F)],
    "geor": [(0x10A0, 0x10FF)],
    "armn": [(0x0530, 0x058F)],
}
_SCRIPT_OF = {
    "ru": "cyrillic", "uk": "cyrillic", "be": "cyrillic", "bg": "cyrillic", "sr": "cyrillic",
    "ar": "arabic", "fa": "arabic", "ur": "arabic", "he": "hebrew",
    "el": "greek", "hy": "armn", "ka": "geor",
    "hi": "deva", "ne": "deva", "bn": "beng", "ta": "tamil", "si": "sinh", "th": "thai",
}
_SKIP = ("zh", "ja", "ko")
_LOWER_OK = {"rohs", "packages", "https", "http", "www", "com", "cn", "pdf", "email"}
_UPPER_OK = re.compile(r"^[A-Z0-9][A-Z0-9/&.\-]*$")

# 放行集的真源是策略库 `latin-allow`（205 行：学名属名/种加词、标准号片段、
# 机构缩写小写形）；本文件的 `_LOWER_OK` 只兜底基础设施词。REG439 之前两处
# 各自为政：库里有 allow 表，判据却只认硬编码 8 个词，导致 el 稿里合法的
# 学名 `Listeria monocytogenes` 的种加词被判「疑似未译」。
_ALLOW_CACHE = {}


def _allow_words(view):
    """放行集：`latin-allow` 词表 ∪ 基础设施兜底词。进程内缓存一次（全库 global）。

    走 `plugins._lexicon`（submit.py 的 view 带库路径）读 `latin-allow`；单测里
    view 是假对象、读不到就用兜底词——数据缺失不让判据崩（C01 另有红线兜
    数据完整性）。直读 glossary.db 的降级层已移除（写入口收窄红线：plugins
    不得引入 sqlite3 模块，2026-12-23 守卫臂 _db_write_surface 回流），库
    不可达时由 integrity 守卫臂报警，插件不自行开库。
    """
    if _ALLOW_CACHE.get("w"):
        return _ALLOW_CACHE["w"]
    got = set(_LOWER_OK)
    vals = []
    try:
        from plugins._lexicon import rows as _rows
        vals = [(r["value"] or "") for r in _rows(view, "latin-allow")]
    except Exception:                                      # noqa: BLE001
        vals = []
    for v in vals:
        v = v.strip().lower()
        if v:
            got.add(v)
    _ALLOW_CACHE["w"] = got
    return got


def _in(v, ranges):
    return any(a <= v <= b for a, b in ranges)


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"https?://\S+", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"(?<!\w)/[\w\-./]{3,}", lambda m: " " * len(m.group(0)), text)
    return text


def _latin_words(text):
    return re.findall(r"[A-Za-z]+", text)


def _ctx(blk, m):
    a, b = max(0, m.start() - 22), min(len(blk), m.end() + 22)
    return blk[a:b].replace("\n", " ").strip()


def _scan(lg, block, ranges, allow=None):
    allow = allow or _LOWER_OK
    out = []
    # 族 A：本地脚本与拉丁字母直接相邻
    for m in re.finditer(r"[A-Za-z]+", block):
        s, e = m.start(), m.end()
        left = block[s - 1] if s > 0 else " "
        right = block[e] if e < len(block) else " "
        if _local_letter(left, ranges) or _local_letter(right, ranges):
            if not _UPPER_OK.match(m.group(0)):
                out.append(("error", "本地脚本词内嵌拉丁「%s」" % m.group(0), _ctx(block, m)))
    # 族 B：独立纯小写拉丁词
    for m in re.finditer(r"(?<![A-Za-z])([a-z]{3,})(?![A-Za-z])", block):
        w = m.group(1)
        if w in allow:
            continue
        out.append(("warning", "疑似未译拉丁词「%s」" % w, _ctx(block, m)))
    return out


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            if lg in _SKIP:
                continue
            script = _SCRIPT_OF.get(lg)
            if not script:
                continue
            ranges = _RANGES[script]
            blocks = list(art.blocks(lg))
            raw = "\n".join(blocks)
            n_local = sum(1 for ch in raw if ord(ch) > 0x2FF and _in(ord(ch), ranges))
            n_latin = sum(1 for ch in raw if ch.isascii() and ch.isalpha())
            if n_local < 20 or n_latin * 3 > n_local:
                continue
            hits = []
            allow = _allow_words(view)
            # F-06 回流（2026-12-17）：母版正文里出现的小写拉丁词是「被引用的
            # 外语原词」（zh 母版「包装上原本印的是西班牙语的 polen」「GB 7718」
            # 一类），译语逐语照抄属正确做法，不该报「疑似未译」。全库实测：
            # zh 母版正文含孤立小写拉丁词 796 个词形 / 534 篇，18 个非拉丁脚本
            # 语向因此被误报（本篇 18 语各 1 处 polen）。放行集按母版实际用词
            # 动态生成，不写死词表；真正的未译整词（母版无此词）仍报。
            mbody = getattr(art, "master_body", "") or ""
            allow = set(allow)
            for _w in re.findall(r"(?<![A-Za-z])([a-z]{3,})(?![A-Za-z])", mbody):
                allow.add(_w)
            for bi, blk in enumerate(blocks, 1):
                if "<!-- original -->" in blk:
                    continue
                for sev, what, x in _scan(lg, _mask(blk), ranges, allow):
                    hits.append((bi, sev, what, x))
            if not hits:
                continue
            n_err = sum(1 for h in hits if h[1] == "error")
            sev = "error" if n_err else "warning"
            parts = ["第%d块 %s：…%s…" % (b, k, x) for b, s, k, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, sev, "%s/%s" % (lg, art.slug),
                 "%s 正文出现拉丁字母混入 %d 处（本地脚本词内嵌 %d / 疑似未译 %d）"
                 "—— %s%s" % (lg, len(hits), n_err, len(hits) - n_err, "；".join(parts), more))
