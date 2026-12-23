# -*- coding: utf-8 -*-
"""P107：同篇近形词异写（拼写差一字符）候选清单

REG334（NMPA 2026 年第 105 号公告）46 语通读实证：fi 把 `tiedonanto`
（通报）写成 `tiedanto`（同篇 3 处，另有十余处正形）、pt 把 `colónias`
写成 `colonias`、nl 生造 `teltelling`、pl 把 `koliformy` 写成 `kotiformy`
——P84 只在**人工已经登记过**该错形时才拦得住，P08 混文字、P72 英文残词、
P78 术语禁用形都不认「本语内部的差一字符」。这类错形有两个共同点：

  ① 与同篇出现的正形只差一个字符（替换或插入一个字母）；
  ② 正形在同篇重复出现，错形往往只出现一两次（改稿只改一处）。

判据据此只在**同篇同语**内闭卷比对长词（≥7 字母）：共享前 4 字符与后 3
字符、长度相同且仅一处字符不同，或长度差 1 且删掉一个字符后完全相等，
出现次数一多一少即报候选。不做跨篇、不读词表。

## REG319 定档：候选改 info，人工裁定沉淀成契约

《专利法（2020 年修正）》48 语全篇实测 220 对近形对，逐语回读**全部 KEEP**：
az `etməlidir/etməməlidir`（应当/不得——正是义务方向相反的合法词对）、
bg `изобретението/изображението`（发明物/图像）、ru `изобретения/изображения`
同型、cs `patentového/patentovaného`、de `angemeldet/angewendet`（已申请/已实施）、
fr `enregistrement/enregistrent`。屈折丰富、构词密集的语言里「差一个字符且
一多一少」是常态；把它当 warning 等于让长法规永远过不了 0 warning 门
（REG344 已报 58 条同型，见 FEEDBACK.md）。

定档口径：
  - 默认 **info**：进报告清单，供逐语人工审计逐条裁定，不计 error/warning；
  - 契约登记 `P107|typo|<lang>` = `高频形|低频形` → 该对判 **error**；
  - 契约登记 `P107|keep|<lang>` = `高频形|低频形` → 该对不再输出。
成对词形大小写不敏感、两侧顺序不计，裁定结果可跨篇复用。
"""
from __future__ import annotations

import re
from collections import Counter

from plugins import _lexicon

RULE = "P107"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "info"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG334 46 语通读实证：fi `tiedanto`（正形 tiedonanto，3 处）、"
          "pt `colonias`（正形 colónias）、nl `teltelling`（生造）、"
          "pl `kotiformy`（正形 koliformy）。这些错形与正形只差一个字符，"
          "既有判据（P08 文字系统、P72 英文残词、P78 术语禁用、P84 人工表）"
          "都看不见；本条做同篇闭卷近形比对，把「同一篇里两种写法只有一字之差」"
          "捞出来交人工裁定。REG319 48 语 220 对实测全为合法异形词对"
          "（含义务方向相反的 etməlidir/etməməlidir），故候选改 info 档；"
          "人工裁定经 `P107|typo|` / `P107|keep|` 契约沉淀，跨篇复用。",
}

_MIN_LEN = 7
_PREFIX = 4
_SUFFIX = 3
_TOKEN_RE = re.compile(r"[^\W\d_]{%d,}" % _MIN_LEN, re.UNICODE)


def _mid_distance(a, b):
    """共享前 4 / 后 3 之后，对**中间段**做编辑距离；不共享时返回大数。

    只看中间段是本判据的精度来源：屈折变化改的是词尾（`method/methods`），
    共享后 3 字符已把它排除；错拼发生在词中（`tiedonanto → tiedanto` 丢
    中间 `on`，`koliformy → kotiformy` 换中间 `l`），所以中间段距离才是
    可疑信号。
    """
    if a == b or len(a) < _MIN_LEN or len(b) < _MIN_LEN:
        return 99
    if a[:_PREFIX] != b[:_PREFIX] or a[-_SUFFIX:] != b[-_SUFFIX:]:
        return 99
    ma, mb = a[_PREFIX:len(a) - _SUFFIX], b[_PREFIX:len(b) - _SUFFIX]
    if not ma or not mb:
        return 99
    prev = list(range(len(mb) + 1))
    for i, ca in enumerate(ma, 1):
        cur = [i]
        for j, cb in enumerate(mb, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _near(a, b):
    """近形判定：7 字母词容 1 处、≥8 字母词容 2 处中间编辑。"""
    return _mid_distance(a, b) <= (2 if min(len(a), len(b)) >= 8 else 1)


# --- 合法屈折配对排除（REG371 收口）-------------------------------------
# 本篇 52 条 info 绝大多数是两类合法屈折：① 仅差受控否定词缀（突厥语
# -mə/-me，如 edildiyi/edilmədiyi）；② 仅差属格/格尾（领属-属格、
# 工具格、单复数内格等，如 esetében/esetekben、beyannameyle/beyannamesiyle）。
# 这两类配对不进近形候选清单，避免真错被合法配对噪音淹没。词干已变的
# 真错（peruutettava/perusteltava 一类）一律不在排除面内。

_NEG_VOWEL = "aeəıiouöü"

# 格尾/领属长尾表（只收不会啃词根辅音的长尾巴；按表序优先匹配）。
_CASE_TAILS = [
    # 突厥语领属-属格 / 工具格 / 复数
    r"si[yi]lə?$", r"siyle$", r"siylə$", r"siyla$", r"sinin$", r"si[yn]$",
    r"nın$", r"nin$", r"nun$", r"nün$",
    r"yle$", r"yla$", r"ile$", r"ilə$",
    r"lar$", r"lər$",
    # 芬兰语内格 / 复数 / 部分格 / 转格
    r"issa$", r"issä$", r"ssa$", r"ssä$", r"ina$", r"inä$",
    r"tta$", r"ttä$", r"ksi$",
    # 克/塞语工具格复数
    r"ima$",
    # 匈牙利语内格 / 复数 / 领属尾
    r"ben$", r"ban$", r"ek$", r"ok$", r"ak$", r"ök$", r"é$", r"ei$",
    # 格鲁吉亚语工具格 / 属格 / 复数
    r"ით$", r"ის$", r"მა$", r"ები$",
]


def _strip_case(w):
    """反复剥离格尾长尾；返回剩余词干。"""
    cur = w
    for _ in range(3):
        prev = cur
        for tail in _CASE_TAILS:
            m = re.search(tail, cur)
            if m:
                cur = cur[:m.start()]
                break
        if prev == cur:
            break
    return cur


def _negation_only(a, b):
    """一对词仅差受控否定词缀：长形删掉一个 m[元音] 音节后与短形逐字相等。"""
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    if len(longer) - len(shorter) not in (1, 2):
        return False
    for i in range(len(longer)):
        for L in (1, 2):
            if i + L > len(longer):
                continue
            seg = longer[i:i + L]
            if seg[0] != "m":
                continue
            if L == 2 and seg[1] not in _NEG_VOWEL:
                continue
            if longer[:i] + longer[i + L:] == shorter:
                return True
    return False


def _case_only(a, b):
    """一对词仅差属格/格尾：剥尾后词干逐字相等且长度 ≥4。"""
    sa, sb = _strip_case(a), _strip_case(b)
    return len(sa) >= 4 and sa == sb and sa != a and sb != b


def _excluded(a, b):
    """合法屈折配对：否定词缀类或格尾类，不进候选。"""
    return _negation_only(a, b) or _case_only(a, b)


def near_pairs(counts):
    """Counter(词形小写) → [(高频形, 低频形, 高频次数, 低频次数)]。"""
    items = [(w, n) for w, n in counts.items()]
    seen, out = set(), []
    for i, (a, na) in enumerate(items):
        for b, nb in items[i + 1:]:
            if a == b:
                continue
            hi, lo = (a, b) if na >= nb else (b, a)
            nhi = max(na, nb)
            nlo = min(na, nb)
            if nhi < 2:
                continue                    # 两个都只出现一次：更像偶合
            if not _near(a, b):
                continue
            if _excluded(a, b):
                continue
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            out.append((hi, lo, nhi, nlo))
    out.sort(key=lambda x: (-x[2], x[1]))
    return out


def _shape(a, b):
    return "|".join(sorted((a.casefold(), b.casefold())))


def _split(value):
    """契约值 `高频形|低频形` → (a, b)；缺分隔符时两侧取同形。"""
    if "|" in value:
        a, b = value.split("|", 1)
        return a.strip(), b.strip()
    return value.strip(), value.strip()


def _verdicts(J):
    """{lang: {shape: role}}；role ∈ {typo, keep}，来自 judge-forms 契约。

    契约 key 形如 `P107|typo|az`，value 写 `高频形|低频形`（顺序不计）。
    """
    out = {}
    for role in ("typo", "keep"):
        for lang, values in J.judge(role).items():
            for value in values:
                a, b = _split(value)
                out.setdefault(lang, {})[_shape(a, b)] = role
    return out


_LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")


def _strip_link_targets(block):
    """剥离 Markdown 链接/图片的 URL 目标部分 `](…)`，保留链接文字 `[alt]`。

    D-14 回流：IMG 块 `![alt](hide-origin-certificate-….webp)` 的文件名
    `certificate` 是路径 slug、非作者正文用词，却与 hr/sl 本语正文词
    `certifikate` 只差一字符，被当近形候选捞成假 info（凡图片路径含
    certificate 等长英文词的稿子都会报）。剥离 `](…)` 目标后只按链接
    文字与本语正文计 token——纯减误报，不漏真近形（链接文字 `[alt]`
    与正文原样保留，仍在检测范围）。
    """
    return _LINK_TARGET_RE.sub("](", block or "")


def run(view, emit):
    J = _lexicon.bind_judge(view, RULE)
    verdicts = _verdicts(J)
    for art in view.articles:
        for lg in sorted(art.parsed):
            counts = Counter()
            for block in art.blocks(lg):
                for tok in _TOKEN_RE.findall(_strip_link_targets(block)):
                    counts[tok.casefold()] += 1
            table = verdicts.get(lg, {})
            for hi, lo, nhi, nlo in near_pairs(counts)[:6]:
                role = table.get(_shape(hi, lo))
                if role == "keep":
                    continue
                sev = "error" if role == "typo" else SEVERITY
                tail = ("（已登记错形，按 error 拦）" if role == "typo"
                        else "（候选，逐语人工裁定；确认合法登记 P107|keep|%s）" % lg)
                detail = ("同篇近形异写「%s」(%d 次) / 「%s」(%d 次) 仅差一个字符，"
                          "请人工确认正形并统一%s" % (hi, nhi, lo, nlo, tail))
                try:
                    emit(RULE, sev, "%s/%s" % (lg, art.slug), detail)
                except ValueError:
                    # 旧核心只认 error/warning：候选档在那种环境下静默跳过，
                    # 不让 info 把整篇检查打成配置故障；已登记错形仍走 error。
                    if sev == "error":
                        raise


