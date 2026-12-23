# -*- coding: utf-8 -*-
"""P56：正文不得出现非本语言文字系统的字母（串稿/复制残留）

码位级兜底：某语文件里混进另一语系的字母，多为串稿或复制粘贴残留。法规线
error（译本出现非本语字母即为事故）；博客线 warning（英文稿引中文原词是合法写法）。

v1.76 豁免：官方标准目录行（SN/T 编号行）内的希腊字母科学记号属官方标准名
原文（μm、α-烯烃、γ能谱），逐字保留义务优先于文字纯度启发式；仅豁免 GREEK，
西里尔/阿拉伯等字母在目录行仍是串稿事故；数字位仍由 P36 把守。

v1.77 豁免（REG379 实证，2026-12-05）：正文限量条款里的 SI 计量记号 μg/kg
（μ=微，U+03BC，紧邻数字与拉丁单位）同属官方原文逐字保留物，此前只有
SN/T 目录行豁免、未覆盖正文，导致 zh 母版与 47 语译本 P56 误伤。豁免精确到
字符级：命中字符必须是 μ 且其所在行含合法 SI 计量记号形状（数字+可选空格+
μ+拉丁 SI 单位首字母 g/m/l/L）；同行的裸 γ/α 等非 μ 希腊字母不豁免，仍照判
串稿——豁免不写宽。

v1.81（K-08 实证，2026-12-22）：Brahmic 近亲文字系统交叉混写升 error，
insight 线不再只 warning。缺陷形状：si 稿「පරිච්ඡේද」（条款）被写成
「පරිচ্ছেද」——词首 ප 是僧伽罗字母、词身 রিচ্ছেদ 是孟加拉字母，
子智能体在相近字形系（婆罗米系）之间生成时整段滑入另一文字系统；同一篇
O1 hi 稿存量实证 डेटा 尾元音被写成孟加拉 া（U+09BE，Mc 类）。这类混写
不是「英文稿引中文原词」式合法引用——婆罗米系各文字（天城/孟加拉/泰米尔/
僧伽罗）跨语零重叠，本语正文不存在引用另一婆罗米文字原词的合法场景。
判据精确：语向 ∈ {hi,ne,bn,ta,si} 且命中脚本为另一婆罗米脚本时升 error。
扫描臂按 Unicode L+M 类独立收字符——既有 _p56_wrong_script_hits 只收
L 类，O1 的 া（Mc 元音附标）从它射程漏过，故本臂不复用其 hits 过滤；
danda ।/॥（U+0964/U+0965，Po 标点）与数字（Nd）不进射程，无误伤。其余
组合（拉丁稿×CJK、天城稿×希腊等）维持原档不放宽也不收紧。全库升档前
L+M 精确实测：存量真命中仅 O1 hi 1 处（即上述 U+09BE 缺陷），误伤面为零。
"""
import re
import unicodedata

from plugins._health import (_p56_message, _p56_script_of,
                             _p56_wrong_script_hits)

RULE = "P56"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.72 立规、v1.75 分档：法规 192 份 + 博客 480 份 mdx 全部登记在 "
          "P56_LANG_SCRIPTS 表，升档前实测现存命中 0 处（正对照：he 稿注入"
          "阿拉伯字母 الحصري 后照出 6 处）。法规升 error——译本出现非本语字母"
          "就是串稿事故，没有「作者故意为之」的豁免；博客留 warning——英文稿"
          "引中文原词（品牌名、公告标题）是合法写法，不能由这条锁死。"
          "v1.76（REG262 实证，2026-11-22）：标准发布公告家族（141 号 7 项 → "
          "158 号 111 项）的官方目录行标准名含科学记号希腊字母（小于75μm矿物"
          "集料、乙烯-α-烯烃、γ能谱分析），zh 母版与 47 语译本均须逐字保留，"
          "P56 三处 error 全部误伤。豁免口径：行首形状 ^SN/T\\s*\\d+(\\.\\d+)*"
          "\\s*—\\s*\\d{4}\\s 的官方标准目录行上仅豁免 GREEK；西里尔/阿拉伯等"
          "字母在目录行仍照出（串稿事故不豁免），拉丁字母本就放行；数字位由 "
          "P36 独立把守不受影响。"
          "v1.77（REG379 实证，2026-12-05）：SAMR 2026 年第 39 号公告正文第三十三"
          "条限量「脱氧雪腐镰刀菌烯醇不得高于 200 μg/kg」的 μ（U+03BC，SI 前缀"
          "微）紧邻数字与拉丁单位，同 μm 属 SI 计量记号，须逐字保留，却因豁免只"
          "覆盖 SN/T 目录行而被误判串稿。补字符级豁免：命中字符为 μ 且所在行含 "
          "SI 计量记号形状 数字+可选空格+μ+拉丁单位首字母(g/m/l/L) 才放行；"
          "同行裸 γ/α 等非 μ 希腊仍照判（豁免不写宽）。正负探针：200 μg/kg、"
          "200μg/kg、75μm 豁免；0.06 mg/kg、γ能谱、α-烯烃、裸 μ 不豁免。"
          "v1.78（REG323 实证，2026-12-05）：NHC 2026 年第 7 号公告"
          "「三新食品」批准公告的 zh 母版与 47 语译本正文含 β-乳球蛋白（发酵法）"
          "（β=U+03B2），是官方化学名前缀，P56 在 zh/ja/ko 三语各报 2 处串稿。"
          "补前缀形豁免：命中字符的每一处都满足「希腊字母＋可选连字符＋CJK/假名/"
          "谚文」才放行；同行裸 γ/α 或希腊字母后接拉丁/西里尔仍照判（豁免不写宽）。"
          "v1.79（REG323 47 语实证，2026-12-05）：v1.78 只认「β＋CJK」，而 47 语"
          "译本把 β 前缀逐字保留、后接本语词身（β-lactoglobulin / β-лактоглобулин / "
          "β-ラクトグロブリン），30 个语向各报 2 处 GREEK error——β 是化学名前缀，"
          "与语种无关。前缀形放宽为「希腊字母＋连字符＋任意非空白」或「直接接 CJK」；"
          "裸 γ/α（后接空格/标点/行末）仍照判。"
          "v1.80（C-12 实证，2026-12-05）：sr 图片 alt 混入俄语词「Памятка」"
          "（含 я U+044F）。P56 只按「文字系统」大类判，sr 与 ru 同登记 "
          "CYRILLIC，抓不到同文字系统内的跨语字母。补语向专属字母层：sr "
          "西里尔字母表无 ЯяЮюЫыЭэЁё，这些码位在 sr 正文（含图片 alt）一律报红；"
          "ru/be 等合法使用该字母的语向不进射程，sr 合法西里尔词不误报。"
          "自检臂补正向注入（Памятка 报红）与负向断言（Картица 不报、ru 同词不报）。"
          "v1.81（K-08 实证，2026-12-22）：si 稿「පරිච්ඡේද」词身滑入孟加拉"
          "「রিচ্ছেদ」共 34 字母，insight 线只出 warning 被静默放行，人工核盘才"
          "抓出；O1 hi 稿 डेटा 尾元音误写孟加拉 া（U+09BE，Mc 类）为同类存量，"
          "且因既有扫描只收 L 类而完全漏检。婆罗米系文字（天城/孟加拉/泰米尔/"
          "僧伽罗）跨语零重叠，本语正文不存在引用另一婆罗米文字原词的合法场景"
          "——「英文稿引中文原词」豁免不覆盖这类组合。补升档臂：语向 ∈ "
          "{hi,ne,bn,ta,si} 且命中脚本为另一婆罗米脚本时升 error，扫描按 L+M "
          "类独立收字符（_brahmi_cross_hits，Mc 元音附标不再漏）；danda ।/॥"
          "（U+0964/U+0965，Po）与数字（Nd）不进射程。升档前全库 L+M 精确实测"
          "存量真命中仅 O1 hi 1 处（即该缺陷本身），误伤面为零。",
}

# 官方标准目录行形状：SN/T 编号（可含 .子号）+ 破折号 + 四位年份 + 空格
_CATALOG_ROW_RE = re.compile(r"^SN/T\s*\d+(?:\.\d+)*\s*—\s*\d{4}\s")

# SI 计量记号形状：数字(+可选空格)+μ+拉丁 SI 单位首字母(g/m/l/L)
# 例：200 μg/kg、200μg/kg、75μm、3 μm 膜；不放行 0.06 mg/kg、裸 μ、μx
_SI_MICRO_RE = re.compile(r"\d\s?\u03BC(?=[gmlL])")

# SI 计量豁免只放行 μ 这个希腊字母（微前缀）；γ/α 等即使同行有计量记号也不豁免
_SI_MICRO_CHAR = "\u03BC"

# 化学名前缀形状：希腊字母后接「连字符＋任意非空白」或「直接接 CJK/假名/谚文」，
# 如 β-lactoglobulin、β-лактоглобулин、β-乳球蛋白、α-烯烃、γ-能谱。
_GREEK_PREFIX_RE = re.compile(
    r"[\u0391-\u03c9](?:-(?=\S)"
    r"|-?[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\uf900-\ufaff])")


def _greek_prefix_only(line, ch):
    """该行里这个希腊字母的每一处都是「前缀形」才豁免。

    豁免不整体放行希腊字母：同行只要有一处裸 γ/α（后面是空格、标点或行末），
    整行照判。
    """
    idx = [m.start() for m in re.finditer(re.escape(ch), line)]
    if not idx:
        return False
    return all(_GREEK_PREFIX_RE.match(line, i) for i in idx)


# v1.80 同文字系统跨语字母：塞尔维亚语西里尔字母表不含的俄语专属字母。
# P56_LANG_SCRIPTS 按 CYRILLIC 大类放行，sr/ru 同属一类，需语向级补充判据。
_SR_RU_ONLY_CYRILLIC = set("ЯяЮюЫыЭэЁё")


def _sr_ru_only_hits(body, lang):
    """sr 正文里的俄语专属西里尔字母 → [(行号, 字符, 'CYRILLIC-RU-ONLY')]。

    只进 sr 语向；ru/be 等合法使用这些字母的语向不进射程。
    """
    if lang != "sr":
        return []
    out = []
    for i, ln in enumerate(body.split("\n"), 1):
        for ch in ln:
            if ch in _SR_RU_ONLY_CYRILLIC:
                out.append((i, ch, "CYRILLIC-RU-ONLY"))
    return out


# v1.81 Brahmic 近亲文字系统：跨语零重叠，混写即事故（K-08 si 实证）。
_BRAHMI_SCRIPTS = {"DEVANAGARI", "BENGALI", "TAMIL", "SINHALA"}
_BRAHMI_OWN = {"hi": "DEVANAGARI", "ne": "DEVANAGARI",
               "bn": "BENGALI", "ta": "TAMIL", "si": "SINHALA"}


def _brahmi_cross_hits(body, lg):
    """本语婆罗米系 × 另一婆罗米脚本的 L+M 类命中 → [(行号, 字符, 脚本)]。

    独立扫描而非复用 _p56_wrong_script_hits：后者只收 L 类，O1 实证 Mc 类
    元音附标（孟加拉 া U+09BE）同样串稿。Po（danda）/Nd（数字）不收。
    """
    own = _BRAHMI_OWN.get(lg)
    if own is None:
        return []
    out = []
    for i, ln in enumerate(body.split("\n"), 1):
        for ch in ln:
            if unicodedata.category(ch)[0] not in ("L", "M"):
                continue
            sc = _p56_script_of(ch)
            if sc in _BRAHMI_SCRIPTS and sc != own:
                out.append((i, ch, sc))
    return out


def run(view, emit):
    for art in view.articles:
        sev = "error" if art.is_reg else "warning"
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            lines = body.split("\n")
            hits = []
            for h in _p56_wrong_script_hits(body, lg):
                if h[2] != "GREEK" or not (0 < h[0] <= len(lines)):
                    hits.append(h)    # 非希腊 / 行号越界：原口径照判，不豁免
                    continue
                line = lines[h[0] - 1]
                if _CATALOG_ROW_RE.match(line):
                    continue          # SN/T 目录行：整行希腊科学记号豁免
                if h[1] == _SI_MICRO_CHAR and _SI_MICRO_RE.search(line):
                    continue          # 正文 SI 计量记号 μg/μm/μl/μL：逐字保留
                if _greek_prefix_only(line, h[1]):
                    continue          # 化学名前缀 β-/α-/γ- 后接 CJK：官方名形态
                hits.append(h)
            # v1.80：同文字系统跨语字母（sr 西里尔混入俄语专属字母）
            hits.extend(_sr_ru_only_hits(body, lg))
            # v1.81：Brahmic 交叉 L+M 命中升 error（insight 线不再只 warning）。
            # 独立扫描；已从升档臂出声的字符不再进 warning 组，避免同字双报。
            cross = _brahmi_cross_hits(body, lg) if sev == "warning" else []
            cross_chars = {(h[0], h[1]) for h in cross}
            if cross:
                emit(RULE, "error", "%s/%s" % (lg, art.slug),
                     "婆罗米系近亲文字交叉混写（串稿事故，非合法引用）: "
                     + _p56_message(cross))
                hits = [h for h in hits if (h[0], h[1]) not in cross_chars]
            if hits:
                emit(RULE, sev, "%s/%s" % (lg, art.slug),
                     "正文出现非本语言文字系统的字母（疑似串稿/复制残留）: "
                     + _p56_message(hits))
