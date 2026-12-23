# -*- coding: utf-8 -*-
"""P132：法规条文的「（一）（二）」款项标记在译语必须写成 (1)(2)，且项数与顺序一致

REG365 实证（2026-12-03）：ar 把母版（一）（二）（三）（四）写成
`(أ)(ب)(ج)(د)`，机检全绿——P25 只比列表行符号（`-` / `*` / `1.`），
P21 只比条目数，P23 只比块类型；**段落内的款项标记既不是列表行、也不改块数**，
落在三条判据的空隙里。读者看到的编号体系因此从「第 1 项」变成「第 أ 项」，
与官方原文的款项序号对不上，也破坏了「45 语同构」里的条款引用锚。

判据：母版块出现 `（N）` 形式的款项标记（N 为本语单字序号）时，
* 译语同块必须出现**阿拉伯数字**包围形 `(1)`…`(n)`（本地数字经 normalize_digits
  归一，bn `(১)` 与 `(1)` 等价）；
* 项数必须与母版一致；
* 出现字母/罗马形（`(a)`、`(أ)`、`(а)`、`(I)`）即判——这是编号体系被替换的信号。
只判形状与项数，不判措辞，不涉及条目内容。

v1.3（REG341 回流 2026-12-04）：排除「款引用形」。译语条文中间出现
`(N) bekezdés`（hu，「第 N 款」）这类引用短语时，该 `(N)` 不是列举项标记，
不得计入 got 序列。REG341 hu 第36/50/51/62 条等引用「23. cikkének (1) bekezdése」
（母版对应「第二十三条第一款」，无（N）列举锚），`(1)` 被计数致 [1,1,2,3] 错位
假红 error。豁免只认「(N) + bekezdés 词形」完整搭配；列举项 `(1) a jel…`
（后接普通词）照计。存量 hu 119 处同形引用探针安全（均为引用形）。

v1.4（REG355 回流 2026-12-05）：母版侧「纯引用块」整体跳过。REG355 母版
b44/b45「1．核查植物检疫证书是否符合本公告第六条第（五）项规定。」的
`（五）` 是**条文交叉引用**，不是枚举项；译语 `(1) … Article 6(5)` 的
`(1)(5)` 被一起计入，判「母版 1 项 / [1,5]」——47 语各 2 块共 94 条假阳。
全库 300 篇母版探针：纯引用块（块内 `（N）` 全为引用形）90 个、混排块
（枚举＋引用共存）29 个、纯枚举块 2974 个。**只跳过纯引用块**（本判据
本就无枚举项可判）；混排块沿用全量序列逻辑、判定一字不变，零回归。
识别规则：`（N）` 前接「条…第」（如「第六条第 | 第三条第一款第」）
或后接「项/款 + 之/的/规定/标点」（如「（五）项的规定」「（三）款，」）；
「（一）项目概况」这类枚举项起始词不误吃（项后接「目」不属引用搭配）。

v1.5（REG331/102/216/323/366/337 回流 2026-12-12）：译语`(N)`的**前置款词**
引用形不计入列举序列。45 语里「第 N 款/项」的书写方向不统一：hu 是后置
`(N) bekezdés`（v1.3 已收），而 en `item (3) of Article 7`、de `Absatz (3)`、
id `ayat (1)`、ro `alineatul (1)`、fr `l'alinéa (2)`、he `משנה (3)` 是**前置**
款词。前置形被当列举项计数后，忠实译稿被判「项数不符」——REG102 id
`Pasal 68 … Pasal 125 ayat (1)` 属此形（正文 `(1)…(4)` 全对），单篇 48 语
连锁报红；REG331 更达 247 块。词表按实证收集（en/de/id/ro/fr/ca/es/he/…），
另收引用串（`items (3) and (5)`、`(1), (2)`）：紧跟已被豁免的引用号、且间隔
仅连接词/逗号的后续 `(M)` 一并豁免。
防误吃：`items: (1) a, (2) b` 的冒号阻断了「词尾 + 可空空白」匹配，真列举照计。
"""
import re

from core.textutil import normalize_digits

RULE = "P132"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["regulation"]
NEEDS = ["body", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG365（《保障措施条例》，2026-12-03）48 语审核回流：ar 第16/36/40 块"
          "把母版「（一）（二）（三）（四）」写成`(أ)(ب)(ج)(د)`，七条数字类判据"
          "（P19/P36/P131）与三条结构类判据（P21/P23/P25）全部放过。"
          "款项标记是法条引用的锚（『不符合第（二）项条件』一类表述全靠它），"
          "换成字母等于换掉编号体系，属于读者可直接看到的错误。"
          "为何不并进 P25：P25 按行首列表符号与缩进比对，款项标记在段落中间，"
          "既不是行首也不是列表；并进去会把「行内符号」和「层级」两种口径混在"
          "一条判据里，回归面扩大到全部列表语向。单开一条、只作用于法规线。"
          "允许本地数字：bn 用 (১)(২)，经 normalize_digits 归一后与 (1)(2) 等价，"
          "不因书写体系差异误伤。"
          "v1.2（REG370 回流 2026-12-03）：比对基准从「连号 [1..n]」改为「母版"
          "标记序列映射出的数字序列」——母版块内逐款重启（一二三四一二三四）是"
          "法规原文形态，译语 (1..4)(1..4) 是忠实镜像；旧口径把 REG370 24 语 × "
          "2 块共 59 处忠实稿判成「顺序不符」。字母形、项数、乱序三类真错照判。"
          "v1.3（REG341 回流 2026-12-04）：hu 款引用形 `(N) bekezdés` 不计入"
          "列举序列——REG341 第36/50/51/62 条「23. cikkének (1) bekezdése」的 "
          "(1) 是引用不是列举项，计数错位致 [1,1,2,3] 假红 error。"
          "v1.4（REG355 回流 2026-12-05）：母版纯引用块整体跳过——REG355 "
          "b44/b45「第六条第（五）/（三）项」的引用号被计入 want，47 语 94 条"
          "假阳；全库纯引用块 90 个（潜伏同类误报 3126 条），混排块 29 个判定"
          "不变。引用形识别＝前接「条…第」或后接「项/款+之/的/规定/标点」。"
          "v1.5（REG331/102/216 回流 2026-12-12）：译语侧「前置款词 + (N)」的"
          "交叉引用不计入序列——en `item (3) of Article 7`、de `Absatz (3)`、"
          "id `ayat (1)`、ro `alineatul (1)` 与 hu 后置形同性质，只是书写方向相反；"
          "旧口径把它当列举项，REG102 id/ro 正文 `(1)…(4)` 全对却被判「项数不符」，"
          "REG331 达 247 块、六篇合计约 600 块。词表按实证收集，另收引用串"
          "（`items (3) and (5)`）；`items: (1)` 的冒号阻断匹配，真列举不受影响。"
          "v1.6（REG28/109 回流 2026-12-12）：混排块引用号双解释。REG28「（一）"
          "证书核查。（1）…第五条第（四）款…（2）…第五条第（二）款…」母版 want="
          "[1,4,2] 含两个款引用号，译语写 `الفقرة (iv)`/`Absatz 4` 时 got 只有枚举项"
          "[1,2]，48 语连环报「项数不符」。现改为「全量序列」与「排除引用形的序列」"
          "任一成立即通过：REG109 块内重复（四）属真枚举、全量解释命中，不被放过；"
          "151838 块全库探针 regress=0、fix=254。"
          " v1.7（REG331/109/120/265/293/295/308/61 回流 2026-12-13）：引用串"
          "整串豁免。v1.3-v1.5 只豁免款词紧邻的单个 `(N)`，并列引用串"
          "`Maddə 71(1), (3), (4) və (6) bəndlərində` 只有末项被剔除，前置项"
          "仍进 got；母版侧「第（一）、（三）、（四）、（六）项」同样只认末项，"
          "两侧不对称造成原绿转红。现改为：① 译语侧以被前置/后置款词确认的 `(N)`"
          "为锚点，向左右扩散，凡仅隔连接词/分隔符的 `(M)` 一并豁免；"
          "② 母版侧并列串（顿号/和/至 + 第）内全部 `（N）` 判为引用，"
          "并把「第（N）项」「第（N）至（M）条要求」纳入引用形；"
          "③ 扩 az `bənd`（含 -ci/-cü 后缀）、bn `নম্বর ধারা/থেকে`、"
          "cs/sk `bod\w*`/`kohd\w*`、de `Nummern`、fi `kohd\w*`、"
          "sq `pika origjinale`、sw `vipengele vya/hadi` 等实证款词。"
          "冒号/句号/分号不在连接词表内，真列举 `items: (1) a, (2) b` 照计；"
          "16215 文件 / 约 15 万块探针 regress=0、fix=248。"
          " v1.8（REG331/120/265/295/323/42 sq·sl 回流 2026-12-13）：款词屈折"
          "形与连接词补录。① sq 款词由 `pika|pikë|pikën|pike` 单数原形放宽为"
          "`pik\w*`，覆盖 `pikat (2) deri (7)`（REG120）、`pikat (3) dhe (4)`"
          "（REG331 b57）；② 连接词表补 sl `in`（`točki (1) in (2)`，REG331 "
          "b19/b27/b57）、sq `dhe`、hy `և`、ka `და`、el `και`、ro `și`、"
          "lt `ir`、lv `un`、vi `và`、pl `oraz`，及区间连接词 sq `deri`、"
          "ro `până`、lt `iki`、lv `līdz`。豁免仍以款词锚点为前提，"
          "真列举 `items: (1) a, (2) b` 照计。16266 文件探针 regress=0、fix=17。"
          " v1.9（REG366/323 回流 2026-12-13）：款词再补五语实证形——"
          "ca `lletra (2)`、it/es `punto (2)`、de `Buchstabe (2)`、"
          "sw `aya ya (2)`。REG366 中「枚举项已改数字、"
          "块尾交叉引用仍为字母」的块，改号后须能被识别为引用，否则改完仍红。"
          "16278 文件探针 regress=0、fix=2。fr `point`/pt `alínea`/he `סעיף`/ne `खण्ड`"
          " 经探针验证会过度豁免（REG265/96 b15、REG5 ne b96 原绿转红——这四块的"
          "绿本就来自全量序列偶然相等，属假绿），"
          "本轮不入表，相关块交人工改写。"
          " v2.1（REG443 回流 2026-12-17）：母版「第N条（M）」省略形——REG443 第41条「应当按照本管理规定第二十七条（三）的要求」中的（三）是条文交叉引用，旧 `_REF_BEFORE` 只认「条…第」与「第」结尾，「第二十七条」以「条」结尾漏判，want 多算一项、23 语被判「母版5项/译语[1,2,3,4]」。全库 361 份法规母版只读探针显示该省略形仅 1 处（即本篇），零误伤；扩 `_REF_BEFORE` 收 `第…条$`，真枚举（（一）项目概况）不受影响。"
" v2.0（REG56/265/295/120/24/293 回流 2026-12-13）：① 紧贴式引注判引用——"
          "条约类译语把「第三条第一款第（一）项」写作 `Article 3(1)(1)`，`(N)` 前紧贴"
          "数字或紧贴 `(数字)` 组时属条文引注，不计列举项（区分：`(4)(5)(6)` 这类"
          "紧贴枚举仍照计，判据要求紧贴组的首组以数字起头）；② 区间/并列连接词补"
          "`through`(en)、`tot`(af/nl)、`تا`(ur/fa)、`إلى/حتى`(ar)、`til`(no/da)、"
          "`hingga/sampai`(id/ms)、`ile/ilə`(tr/az)、`עד/ו`(he)、`dək`(az)、"
          "`اور`(ur)。16309 文件探针 regress=0、fix=39。"
          " v2.2（2026-12-22 存量回流批，REG116/323/340/337/42/216/314/96/265/345 等实证）："
          "① 前置款词脚本词干表独立（_REF_PRE_SCRIPT）——ar/he/西里尔/希腊/亚美尼亚/"
          "格鲁吉亚/印度诸语/僧伽罗/泰米尔/泰语/CJK 的款词带屈折尾缀（`الفقرة`、`סעיף`、"
          "`пункту`、`குறிப்பிட்ட` 类），统一按「词干+本脚本尾缀」判前置引用；"
          "② 引用串连接词扩表（si `සහ/හා`、ta `அல்லது` 等）与后置款词补 `உறுப்பு`、"
          "`කරුණ`、`yarımbənd`、hu `pont…` 屈折；REG42 si/ta（同一项内引用第十五条(3)(4)(6)(7)）；"
          "③ 区间引注 `_RANGE`：`(1) 至 (3)`、`(1)-(5)`、`(1) से (5)` 两侧范围串属条文"
          "交叉引用，整段不计入（REG340 bs、REG323 pl/az 等）；"
          "④ 全角 `（N）` 变体只作第二解释（`_flat_variants`）：日/亚美尼亚等语保留母版全角"
          "款项形、与半角 `(N)` 并存时不得双计（REG443 hy b42、REG56 ja b25 实测）；"
          "⑤ 母版同块款级中文（一）与目级数字 `（N）` 按位合并成全量序列解释（_ZH_DIGIT）："
          "REG116/323/340/337 等译文逐项镜像含内层序号时放行（旧口径只认中文标记）；"
          "⑥ `_raw_items` 忠实镜像全量序列兜底：扩豁免词后 got 缩小，若译文逐项镜像母版"
          "全量序列仍放行，保证 regress=0；"
          "⑦ `_LETTER` 加词界前瞻：词尾括号缀 `juan(a)` 不误判为字母形编号；"
          "⑧ 全库 48 语约 15 万块探针：原判 276 块 → 本版 131 块（145 块判绿）、regress=0；"
          "余下 131 块经逐块直读均为稿件真实缺陷（字母/罗马形充款项、英文正文缺款项"
          "标记、泰语数词 `(หนึ่ง)` 等），另批改稿，不再放宽判据。"
          " v2.3（2026-12-22 存量回流续批）：① 泰语前置款词补 `อนุ`（`อนุ (3)` = 第 3 项，"
          "REG42 th b38 同一项内引用第十五条(3)(4)(6)(7) 实证）；② 引用串连接词补乌克兰语"
          " `та`（`підпунктів (1), (2), (3) та (4)` 整串豁免，REG265/96 uk b15 实证）；"
          "③ 区间引注补乌尔都语 `سے`（`(1) سے (3)`，REG340 ur b139 实证）。"
          "全库 15 万块探针 regress=0（本批只放宽三类引用豁免，不改枚举判定）。",
}

# 母版款项：（一）（二）…
_ZH_ITEM = re.compile("（([一二三四五六七八九十百]+)）")
# 译语款项：半角 (N)，允许本地数字（先归一）
_ITEM = re.compile(r"\((\d{1,2})\)")
# 字母/罗马形：a b c / أ ب ج / а б в / I II III
_LETTER = re.compile(r"(?<![^\W\d_])\(([A-Za-z\u00c0-\u024f\u0370-\u03ff\u0400-\u04ff"
                     r"\u0621-\u064a]|I{1,3}|IV|V|VI{0,3}|IX|X)\)")
# 款引用形（v1.3）：(N) + 本语「款」词——该 (N) 不是列举项标记。
# 只收实证语向（hu bekezdés）；其他语向的引用形经存量探针无计数干扰，不预收。
_REF_ITEM = re.compile(
    r"\((\d{1,2})\)(?:-c[üu]|-ci|-inci)?\s*(?:bekezd[ée]s\w*|bənd\w*|নম্বর(?:\s*ধারা\w*)?"
    r"|yarımbənd\w*|numaralı|කරුණ[\u0D80-\u0DFF]*|உறுப்பு[\u0B80-\u0BFF]*"
    r"|pont(?:ban|jában|jára|jai\w*|okban|ból|ig|nál))", re.I)

# 前置款词引用形（v1.5）：`<款词> (N)`——`(N)` 前紧邻「第 N 款/项」的词。
# 词表按 REG331/102/216/323/366/337 实证收集（en item、de Absatz、id ayat、
# ro alineatul、fr l'alinéa、ca l'apartat、es apartado、he משנה、hy կետ、ta உட்பிரிவு、
# ar بند/شق/الفقرة、fa بند、ur شق、sw cha、ms butiran、sk bode、sl točki、sq pika、
# fi kohdassa、no/da punkt、bg точка、uk пункті …）。
# 冒号/逗号紧跟词尾时不匹配（`items: (1)` 是真列举），故匹配以「词 + 可空空白」收尾。
_REF_PRE = re.compile(
    r"(?i)(?<![^\W\d_])(?:items?|butir\w*|nummers?|cha|bods?|bodes?|bodus?|bod\w*"
    r"|točk\w*|tačk\w*|pik\w*|pikë\w*|pika(?:\s+\w+){0,2}|punkt\w*|punk\w*|punct\w*|punt\w*"
    r"|apartad\w*|apartat\w*|alinéa\w*|alineat\w*|alinea\w*|paragra\w*|parágra\w*|paràgraf\w*|paragraphs?"
    r"|párrafo\w*|perenggan|ayat\w*|abs[äa]tz\w*|artikel\w*|art\w*|ustęp\w*|ust|lid\w*|led\w*|stk\w*"
    r"|fıkra\w*|inciso\w*|inc[íi]s\w*|numeral\w*|điểm\w*|khoản\w*|mục\w*|điều\w*|cikk\w*|pont\w*"
    r"|bekezd\w*|kohda\w*|kohd\w*|kohta\w*|moment\w*|styck\w*|satz\w*|nummer\w*|nummern?"
    r"|buchstabe\w*|littera\w*|litera\w*|lettera\w*|lett\w*|komma\w*|capo\w*"
    r"|člán\w*|član\w*|odst\w*|odsek\w*|písm\w*|stav\w*"
    r"|madde\w*|madd\w*|bent\w*|bənd\w*|yarımbənd\w*|numaral\w*|sayılı"
    r"|kifungu\w*|aya(?:\s+ya)?\w*|vipengele\w*|kipengele\w*|vya|paragraaf\w*|onder|punto\w*"
    r"|lletra\w*|subclause\w*|clause\w*|section\w*|subpara\w*|sub-para\w*|point\w*|letter\w*"
    r"|neni|shkronj\w*|straipsn\w*|punkts|punkta\w*|artikl\w*|kappale\w*|pkt"
    r"|с|по|из|от|до|з|па|ад|tai|kidogo|nr\.|n[úu]mero\w*"
    r")\s*(?:\d{1,3}\s*)?$")

# 脚本词干版（v2.4）：阿拉伯/希伯来/西里尔/希腊/亚美尼亚/格鲁吉亚/印度诸语/泰语/ CJK
# 不用词界前瞻：泰语与印地语连写、后缀附着（অনুচ্ছেদের、סעיף קטן），统一以「词干 + 本脚本尾缀」收尾。
_REF_PRE_SCRIPT = re.compile(
    r"(?i)(?:البنود|بنود|البند|بند|شق|الفقرة|فقرة|فقر|ماده|مادة|مواد|مورد|مذکورہ|کے\s+مد|پاراگراف)[\u0600-\u06FF]*\s*$"
    r"|(?:סעיף|סעיפים|שבסעיף|בסעיף|משנה|פיסקה|פסקה|קטן)[\u0590-\u05FF]*\s*$"
    r"|(?:пункт|пункц|артыкул|стат|част|абзац|параграф|точк|тачк|алине|раздел|подпункт|підпункт|член|бенд)[\u0400-\u04FF]*\s*$"
    r"|(?:άρθρ|παράγραφ|εδάφι|σημεί|στοιχεί)[\u0370-\u03FF]*\s*$"
    r"|(?:հոդված|կետ|մաս|ենթակետ|պարբերութ|նաև)[\u0530-\u058F]*\s*$"
    r"|(?:მუხლ|პუნქტ|ნაწილ|ქვეპუნქტ)[\u10A0-\u10FF]*\s*$"
    r"|(?:खंड|खण्ड|बिंदु|बिन्दु|बुँदा|बन्द|अनुच्छेद|धारा|पैराग्राफ|उपखंड|क्रमांक|दफा|अथवा)[\u0900-\u097F]*\s*$"
    r"|(?:অনুচ্ছেদ|ধারা|উপবিভাগ|দফা|অধ্যায়|এর)[\u0980-\u09FF]*\s*$"
    r"|(?:වගන්තිය|ඡේදය|අනු|ලක්ෂ්‍ය|වගන්ති|ඉහත|සිට|දක්වා|කරුණ)[\u0D80-\u0DFF]*\s*$"
    r"|(?:உட்பிரிவு|பிரிவு|விதி|புள்ளி|இணைப்பு|அல்லது|மேற்கண்ட|முதல்|வரை|பத்தி|உருப்படி|உறுப்பு)[\u0B80-\u0BFF]*\s*$"
    r"|(?:ข้อ|อนุ|วรรค|รายการ|มาตรา|ตอน|บท)\s*$"
    r"|(?:第|条|款|项|項|目|号|號|호|항|조)\s*$")

# 引用串（v1.5）：`items (3) and (5)` / `(1), (2)`——已被豁免的引用号之后，
# 间隔仅连接词或分隔符的后续 `(M)` 同属引用，一并豁免。
_REF_CHAIN = re.compile(
    r"(?i)^[\s,、،]*(?:(?:and|or|und|oder|in|et|dhe|և|და|και|și|ir|un|và|oraz|through|tot|تا|إلى|حتى|til|hingga|sampai|ile|עד|dək|ila|اور|ו|ilə|deri|până|iki|līdz|ou|ve|y|e|i|и|или|و|أو"
    r"|dan|og|och|en|és|ja|na|to|do|a|à|až|bis|və|habelə|hadi|থেকে|ও|এবং|till|til|la|al|hasta|met|tot|ol|até|до|по|с|з|па|przez|od|v|y|i|e|ו|یا|або|או|বা|أم|अथवा|वा|அல்லது|හෝ|หรือ|또는|又は|或|đến|tới|và|سے|तक|सह|තक|ถึง|සිට|දක්වා|முதல்|வரை|부터|까지|から|まで|සහ|හා|මෙන්|та|/|-|–|—)[\s,、،]*)*$")
_CHAIN_MAX = 14
# 区间引用形（v2.7）：`(1) 至 (3)` / `(1)-(5)` / `(1) से (5)`——两侧紧邻、
# 中间仅为范围连接词或破折号，是「第 1 至 3 项」一类条文交叉引用，不是列举项。
_RANGE = re.compile(
    r"\(\d{1,2}\)\s*(?:[-–—~〜]|to|through|thru|se|से|तक|تا|إلى|الى|到|至|から|まで"
    r"|부터|까지|ถึง|සිට|දක්වා|வரை|முதல்|ila|ile|ilə|tot|till|bis|až|hasta|до|по|с|z|pa"
    r"|tai|ou|az|do|deri|iki|līdz|până|pana|al|hacia|a|à|سے)\s*\(\d{1,2}\)")
assert _RANGE is not None

# 母版条文引用形上下文（v1.4）：`（N）` 前后 14/2 字符窗口。
# 前接「条…第」（允许中间最多 8 字，如「第三条第一款第」）；
# 后接「项/款」且紧跟 之/的/规/所/标点/空白/行尾（「（五）项的规定」）。
# 「（一）项目概况」的「项」后接「目」不满足，故不误吃枚举项。
_REF_BEFORE = re.compile(r"(?:条[^。；，\n]{0,8}第|第|第[^。；，\n]{0,10}条)$")  # v2.1: 「第二十七条（三）」省略形
_REF_AFTER = re.compile(r"^\s*[项款条](?:之|的|规|所|和|及|与|或|内|中|要|求|第|至|"
                            r"，|。|、|；|,|;|\s|$)")

# 母版款项序号（一～十）→ 阿拉伯数字；款项标记极少过十，逐字映射即可
_ZH_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
           "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _zh_seq(markers):
    """母版标记序列 → 期望的译语数字序列（保留块内逐款重启号的原生形状）。

    REG370 实证：母版块内两款各带（一）～（四）是法规原文形态，
    译语 (1..4)(1..4) 是忠实镜像；旧口径强求 [1..8] 连号反而判错忠实稿。
    """
    out = []
    for mk in markers:
        if mk.isdigit():
            out.append(int(mk))
            continue
        if "十" in mk:
            a, _, b = mk.partition("十")
            out.append((_ZH_NUM.get(a, 0) * 10 if a else 10)
                       + (_ZH_NUM.get(b, 0) if b else 0))
        elif "百" in mk:
            out.append(100)
        else:
            out.append(_ZH_NUM.get(mk, 0))
    return out


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


_GLUED2 = re.compile(r"\d\(\d\)$")
_FW_ITEM = re.compile(r"（\s*(\d{1,2})\s*）")


def _got_items(flat):
    """列举项序列：全部 `(N)` 减去引用形（v1.7 整串豁免）。

    v1.5 只认「款词紧邻的单个 (N)」，并列引用串 `Maddə 71(1), (3), (4) və (6)
    bəndlərində` 只有末项被豁免，前置项仍进序列；母版侧 v1.7 已把整串判为引用，
    两侧不对称造成原绿转红。现引入锚点双向扩散：凡被后置/前置款词确认的 (N)，
    与其仅隔连接词或分隔符（_REF_CHAIN）的相邻 (M) 同属该引用串，一并豁免。
    冒号/句号/分号不在连接词表内，真列举 `items: (1) a, (2) b` 不受影响。
    """
    items = list(_ITEM.finditer(flat))
    ref_spans = [m.span(1) for m in _REF_ITEM.finditer(flat)]
    refs = set()
    for i, m in enumerate(items):
        if any(a <= m.start(1) < b for a, b in ref_spans):
            refs.add(i)
        # v2.0 紧贴引注：`Article 3(1)(1)`、`第3条(1)`——`(N)` 前紧贴数字或 `)`，
        # 无空白分隔，属条文引注编号，不是列举项。
        if m.start() > 0 and (flat[m.start() - 1].isdigit()
                              or _GLUED2.search(flat[max(0, m.start() - 4):m.start()])):
            refs.add(i)
        win = flat[max(0, m.start() - 30):m.start()]
        if _REF_PRE.search(win) or _REF_PRE_SCRIPT.search(win) \
                or _REF_PRE_SCRIPT.search(re.sub(r"\d{1,3}\s*$", "", win)):
            refs.add(i)
    range_spans = [m.span() for m in _RANGE.finditer(flat)]
    if range_spans:
        for i, m in enumerate(items):
            if any(a <= m.start() < b for a, b in range_spans):
                refs.add(i)
    for anchor in list(refs):
        for direction in (-1, 1):
            j = anchor
            while True:
                k = j + direction
                if not (0 <= k < len(items)):
                    break
                gap = flat[items[j].end():items[k].start()] if direction > 0 \
                      else flat[items[k].end():items[j].start()]
                if not gap.strip() or len(gap) > _CHAIN_MAX or not _REF_CHAIN.match(gap):
                    break
                if k in refs:
                    j = k
                    continue
                refs.add(k)
                j = k
    return [int(m.group(1)) for i, m in enumerate(items) if i not in refs]


_REF_SERIES_SEP = re.compile(r"[\s、，,和及与或至到]*(?:第)?")


def _is_ref(block, m):
    """该 `（N）` 标记是否条文引用形（v1.4 + v1.7 并列引用号）。"""
    pre = block[max(0, m.start() - 14):m.start()]
    post = block[m.end():m.end() + 2]
    if _REF_BEFORE.search(pre) or _REF_AFTER.match(post):
        return True
    # v1.7：母版「第（一）、（三）、（四）、（六）项」这类并列引用号中，
    # 只有末项紧跟「项/款」，前几项后接顿号/第/和，旧口径只认末项，
    # 导致译语侧词表扩展后双侧序列不再对称。并列串内全部标记按引用处理。
    marks = list(_ZH_ITEM.finditer(block or ""))
    for i, mi in enumerate(marks):
        if mi.start() != m.start():
            continue
        for j in range(i, len(marks)):
            if j > i:
                gap = block[marks[j - 1].end():marks[j].start()]
                if not _REF_SERIES_SEP.fullmatch(gap):
                    break
            if _REF_AFTER.match(block[marks[j].end():marks[j].end() + 3]):
                return True
        break
    return False


def _all_ref(block):
    """块内 `（N）` 是否全为条文引用形（无枚举项可判，v1.4）。"""
    marks = list(_ZH_ITEM.finditer(block or ""))
    return bool(marks) and all(_is_ref(block, m) for m in marks)


_ZH_DIGIT = re.compile("（(\\d{1,2})）")


def _raw_items(flat):
    """全部 (N)（不做引用豁免），供「忠实镜像全量序列」对位用（v2.3）。"""
    return [int(m.group(1)) for m in _ITEM.finditer(flat)]


def _aligned(block, marks, got, raw=None):
    """译语序列是否与母版款项对齐（v1.6 双解释 + v2.0 全量目级序列）。

    解释一：母版全部 `（N）` 逐项对位（含混排块里的引用号）——REG109 块内
            重复（四）属真枚举，靠这一条命中，不被放宽放过。
    解释二：剔除 `_is_ref` 判为引用形的标记后对位——REG28「…第五条第（四）款…」
            译语写 `الفقرة (iv)` 时引用号不进 got，靠这一条消除假红。
    解释三（v2.0）：母版块内去重痕迹的目级 `（N）` 数字标记（如 REG116 b45
            「（一）…（1）…（5）；（二）…」）与款级中文标记按阅读顺序合并成
            全量序列，译语 `(1)…(1)…(5)(2)…` 忠实镜像时按全量对位放行——
            旧口径只认中文标记，got 多出内层序号致 47 语全判不符。
    """
    allseq = _zh_seq([m.group(1) for m in marks])
    if got == allseq:
        return True
    # v2.3：译语引用豁免扩词后 got 会缩小，若译语「逐项镜像」母版全量序列
    # （含引用号，如 REG431 fr `points (5),(6),(7),(8)`、REG56 hy 首句引注），
    # 仍按全量对位放行，避免扩词造成原绿转红。
    if raw is not None and raw == allseq:
        return True
    nonref = _zh_seq([m.group(1) for m in marks if not _is_ref(block, m)])
    if nonref and got == nonref:
        return True
    full = sorted([(m.start(), m.group(1)) for m in marks] +
                  [(m.start(), m.group(1)) for m in _ZH_DIGIT.finditer(block or "")])
    return got == _zh_seq([x[1] for x in full])


def _flat_variants(l):
    """译语文本的归一化变体（v2.8）：半角 `(N)` 为主序列；全角 `（N）` 只在
    作为主序列对位失败时作第二解释（日/亚美尼亚等语保留母版全角款项形，
    不得覆盖半角序列——REG443 hy b42、REG56 ja b25 曾因直接转换致双计）。"""
    base = normalize_digits(l)
    yield base
    if _FW_ITEM.search(base):
        yield _FW_ITEM.sub(r"(\1)", base)


def _passes(block, marks, l):
    for flat in _flat_variants(l):
        if _aligned(block, marks, _got_items(flat), _raw_items(flat)):
            return True
    return False


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        zb = _blocks(art.body(ml))
        for lg in sorted(art.langs):
            if lg == ml:
                continue
            lb = _blocks(art.body(lg))
            if len(lb) != len(zb):
                continue                      # 块数不符由 P23 报，这里不重复
            for i, (z, l) in enumerate(zip(zb, lb), 1):
                marks = list(_ZH_ITEM.finditer(z))
                want_list = [m.group(1) for m in marks]
                want = len(want_list)
                if not want:
                    continue
                # v1.4：纯引用块跳过——块内（N）全是「第X条第（N）项/款」交叉
                # 引用，没有枚举项；REG355 b44/b45 的 94 条假阳由此归零。
                if all(_is_ref(z, m) for m in marks):
                    continue
                letters = _LETTER.findall(l)
                if letters:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第 %d 块款项标记写成字母/罗马形 %s，母版为（一）（二）"
                         "共 %d 项，须写 (1)(2)…" % (i, "(/%s)" % "/".join(letters[:4]),
                                                     want))
                    continue
                if _passes(z, marks, l):
                    continue
                flat = list(_flat_variants(l))[-1]
                got = _got_items(flat)
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第 %d 块款项标记项数或顺序不符：母版 %d 项，本语言 %s"
                     % (i, want, "[%s]" % ", ".join(str(x) for x in got) or "无"))


