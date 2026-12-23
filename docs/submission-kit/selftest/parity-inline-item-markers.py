# -*- coding: utf-8 -*-
"""自检：P132 —— 母版「（一）（二）」款项标记在译语必须写 (1)(2)，项数与顺序一致

官方尺 regulation 正文没有款项标记，注入必须自建锚点：

  ① 母版与译稿（en）各追加一个块：
     zh「（一）甲项；（二）乙项。」／en「(1) item A; (2) item B.」
     此时项数 2=2、顺序 1,2 → 不报红（基线本来就该绿）；
  ② 把 en 的 `(2)` 改成 `(b)` → 编号体系被替换 → 报 P132 error；还原即转绿。

只改一处标记就同时验证「项数一致放行」与「字母形判红」。字母形的判红同时覆盖
REG365 ar `(أ)(ب)` 的实证形状（阿拉伯字母在判据的字母区间内）。

v1.3 行为断言（REG341 回流）：款引用形 `(1) bekezdés` 不计入列举序列，
真列举 `(1) a jel…` 照计；混排时只剔引用形。

v1.4 行为断言（REG355 回流）：母版纯引用块（`（N）` 全为「第X条第（N）项」）
整体跳过、不报红；真枚举块与混排块照旧判。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

ZH_ADD = "\n\n（一）甲项；（二）乙项。"
EN_ADD = "\n\n(1) item A; (2) item B."


def _blocks(body):
    return [b for b in re.split(r"\n\s*\n", body) if b.strip()]


def mutate(work):
    zh = H.lang_file(work, "zh", kind="regulation")
    en = H.lang_file(work, "en", kind="regulation")
    for p, add in ((zh, ZH_ADD), (en, EN_ADD)):
        b = _blocks(H.body_of(p))
        if not b:
            raise RuntimeError("官方尺正文为空，注入点不存在")
        b[0] = b[0].rstrip() + add
        H.write_body(p, "\n\n".join(b) + "\n")
    body = H.body_of(en)
    if "(2)" not in body:
        raise RuntimeError("译稿锚点未写入，注入点不存在")
    H.write_body(en, body.replace("(2)", "(b)", 1))


def mutate_restart_mirror(work):
    """REG370 回流负向控制：母版块内逐款重启（一二三四 + 一二），译语若连成
    (1)..(6) 则顺序与母版重启形状不符，必须报红（防「连号放行」回潮）。"""
    zh = H.lang_file(work, "zh", kind="regulation")
    en = H.lang_file(work, "en", kind="regulation")
    zh_add = ("\n\n（一）甲项；（二）乙项；（三）丙项；（四）丁项。"
              "第二款：（一）子项；（二）丑项。")
    en_add = ("\n\n(1) item A; (2) item B; (3) item C; (4) item D; "
              "(5) item E; (6) item F.")
    for p, add in ((zh, zh_add), (en, en_add)):
        b = _blocks(H.body_of(p))
        b[0] = b[0].rstrip() + add
        H.write_body(p, "\n\n".join(b) + "\n")


def mutate_ref_only(work):
    """v1.4 正向控制：母版纯引用块 + 译语「(1) … (5)」形。
    旧 v1.3 判「母版 1 项 / [1,5]」报红；v1.4 跳过纯引用块，必须**不报**。
    用 mode="green" 借力：基线上该块本来就该绿，注入后仍绿即通过。"""
    zh = H.lang_file(work, "zh", kind="regulation")
    en = H.lang_file(work, "en", kind="regulation")
    for p, add in ((zh, "\n\n1．核查植物检疫证书是否符合本公告第六条第（五）项规定。"),
                   (en, "\n\n(1) Verify whether the certificate complies with "
                        "the provisions of Article 6(5) of this announcement.")):
        b = _blocks(H.body_of(p))
        b[0] = b[0].rstrip() + add
        H.write_body(p, "\n\n".join(b) + "\n")


def _load_mod(tag):
    import importlib.util as _ilu
    _draft = Path(__file__).resolve().parent.parent / "plugin" / "parity-inline-item-markers.py"
    _src = _draft if _draft.exists() else Path(H.KIT) / "plugins" / "parity-inline-item-markers.py"
    spec = _ilu.spec_from_file_location(tag, str(_src))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check_seq_layer():
    """序列映射层断言：母版重启形状映射保真；连续形状不受影响。"""
    mod = _load_mod("p132mod")
    ok = (mod._zh_seq(["一", "二", "三", "四", "一", "二"]) == [1, 2, 3, 4, 1, 2]
          and mod._zh_seq(["一", "二", "三"]) == [1, 2, 3]
          and mod._zh_seq(["十", "十一"]) == [10, 11])
    return ok


def _check_ref_exempt():
    """v1.3（REG341 回流）：款引用形剔除断言。"""
    mod = _load_mod("p132ref")
    # 引用形不计入
    if mod._got_items("23. cikkének (1) bekezdése vagy 24. cikke") != []:
        return False
    # 真列举照计
    if mod._got_items("figyelmeztetést ad: (1) a jel, (2) a megnevezés") != [1, 2]:
        return False
    # 混排：只剔引用
    if mod._got_items("16. cikke (1) bekezdése szerint: (1) tilos, (2) tilos") != [1, 2]:
        return False
    return True


def _check_ref_only_skip():
    """v1.4（REG355 回流）：纯引用块跳过断言。

    分类口径：前接「条…第」或后接「项/款+之/的/规定/标点」＝引用形。
    """
    mod = _load_mod("p132skip")
    # 纯引用块：REG355 b44 原文形 → 应跳过（True）
    if not mod._all_ref("1．核查植物检疫证书是否符合本公告第六条第（五）项规定。"):
        return False
    # 纯引用块：条-款-项三层引用（「第三条第一款第（一）项」）→ 跳过
    if not mod._all_ref("本办法第三条第一款第（一）项所述货物。"):
        return False
    # 真枚举块：不得跳过
    if mod._all_ref("（一）甲项；（二）乙项。"):
        return False
    # 「（一）项目概况」不得被误吃成引用
    if mod._all_ref("（一）项目概况；（二）备案材料。"):
        return False
    # 混排块（引用＋枚举共存）不得整体跳过
    if mod._all_ref("第四条第（一）项定义：（一）甲；（二）乙。"):
        return False
    # 无标记块 → False（不是引用块）
    if mod._all_ref("普通段落，无款项标记。"):
        return False
    return True


def _check_ref_pre_exempt():
    """v1.5（REG331/102 回流）：前置款词引用形 + 引用串剔除断言。

    45 语里「第 N 款/项」书写方向不统一：hu 后置（v1.3 已收），
    en/de/id/ro/fr 是**前置款词**。前置形被当列举项计数是 v1.5 修掉的真缺陷。
    """
    mod = _load_mod("p132pre")
    # 前置款词引用形 → 不计入
    if mod._got_items("the court specified in item (1) of the preceding paragraph") != []:
        return False
    if mod._got_items("nach Absatz (3) gilt Folgendes für alle") != []:
        return False
    if mod._got_items("sesuai ketentuan Pasal 125 ayat (1) Undang-Undang") != []:
        return False
    if mod._got_items("conform articolului 125 alineatul (1) din lege") != []:
        return False
    # 引用串：(3) and (5) / (1), (2) → 一并豁免
    if mod._got_items("in accordance with items (3) and (5) of Article VI") != []:
        return False
    if mod._got_items("under item (1), (2) of the Annex hereto") != []:
        return False
    # 真列举照计（无款词前缀）
    if mod._got_items("the following apply: (1) item A, (2) item B") != [1, 2]:
        return False
    # 冒号阻断：`items: (1) a` 是真列举，不得被「前置款词」误吃
    if mod._got_items("the items: (1) alpha, (2) beta") != [1, 2]:
        return False
    # v1.3 后置形不回归
    if mod._got_items("a 23. cikk (1) bekezdése szerint") != []:
        return False
    return True


def _check_mixed_ref_dual():
    """v1.6（REG28/109 回流）：混排块引用号双解释断言。

    ① REG28 形：母版「（一）…第五条第（四）款…（二）…」want=[1,4,2]，
       译语把款引用写成 `الفقرة (iv)` 时 got=[1,2] → 必须放行；
    ② REG109 形：块内重复（四）是真枚举，got=[1,2,3,4,4] 与全量解释一致
       → 必须放行（旧口径已放行，不得因放宽而改变）；
    ③ 真错（母版 2 项、译语 3 项且无引用号可解释）→ 必须仍判红；
    ④ 排除引用形后仍不等（母版 [一,二]，译语 [1,3]）→ 必须判红。
    """
    mod = _load_mod("p132dual")

    def align(block, got):
        marks = list(mod._ZH_ITEM.finditer(block))
        return mod._aligned(block, marks, got)

    # ① REG28：引用号不进 got，但「排除引用形」解释成立
    #    改写后形态＝外层 (1) + 内层数字点 1./2. + 款引用 الفقرة (4)/(2)，
    #    故 got 只有 [1]；母版全量 [1,4,2]，剔除（四）（二）后 [1] → 放行。
    b1 = ("（一）证书和标识核查。（1）核查植物检疫证书是否符合本公告第五条第（四）款"
          "的规定。（2）核查标识是否符合本公告第五条第（二）款的规定。")
    if not align(b1, [1]):
        return False
    # ② REG109：全量解释成立（重复（四）为真枚举）
    b2 = "（一）甲；（二）乙；（三）丙；（四）丁；（四）戊。"
    if not align(b2, [1, 2, 3, 4, 4]):
        return False
    # ③ 真错：无引用号可解释的多余项
    if align("（一）甲；（二）乙。", [1, 2, 3]):
        return False
    # ④ 引用号剔除后仍对不上
    b4 = "（一）甲；（二）乙，第五条第（三）款另有规定。"
    if align(b4, [1, 3]):
        return False
    return True



def _check_ref_series():
    """v1.7（REG331/120 回流）：引用串整串豁免 + 真列举不误吃。

    ① 并列引用串只末项带款词 → 整串都不得计入列举序列；
    ② 母版「第（一）、（三）、（四）、（六）项」全部判引用；
    ③ 母版「第（六）至（八）条要求」整串判引用；
    ④ az -ci/-cü 后缀、bn `থেকে`、sw `hadi` 等实证连接形；
    ⑤ 负向控制：真列举 + 分号后的引用，列举项必须照计。
    """
    mod = _load_mod("p132series")
    # ① az 并列引用：锚点在末项 `bəndlərində`，向左整串豁免
    if mod._got_items("bu qaydaların Maddə 71(1), (3), (4) və (6) "
                      "bəndlərində nəzərdə tutulan tədbirlər") != []:
        return False
    # ② 母版并列引用串：只有（二）（三）是真枚举
    z = ("第七十四条本细则第七十一条第（一）、第（三）、第（四）、第（六）项"
         "规定的卫生处理；（二）对染疫嫌疑人实施除虫；（三）必要时除鼠。")
    nonref = [m.group(1) for m in mod._ZH_ITEM.finditer(z)
              if not mod._is_ref(z, m)]
    if nonref != ["二", "三"]:
        return False
    # ③ 母版范围引用「第（六）至（八）条要求」→ 纯引用块
    if not mod._all_ref("按照上述第（六）至（八）条要求传输、提交的电子信息。"):
        return False
    # ④ 各语向实证形态
    if mod._got_items("Əvvəlki bəndin (1)-ci bəndində göstərilən idarə, "
                      "habelə (3)-cü bənddə göstərilən orqan") != []:
        return False
    if mod._got_items("এই দফার (1) থেকে (4) নম্বর উপ-ধারায় তালিকাভুক্ত") != []:
        return False
    if mod._got_items("vifungu vya (6) hadi (8) vilivyotajwa") != []:
        return False
    if mod._got_items("podle bodů (6) až (8)") != []:
        return False
    # ⑤ 负向控制：真列举不因句尾引用被吞
    if mod._got_items("the following apply: (1) item A, (2) item B; "
                      "see item (3) of Article 7") != [1, 2]:
        return False
    if mod._got_items("the items: (1) alpha, (2) beta") != [1, 2]:
        return False
    return True


def _check_ref_flection():
    """v1.8（REG331/120/265/295/323/42 回流）：款词屈折形 + 并列/区间连接词。

    ① sl `točki (1) in (2)`：双数形锚点 + `in` 连接，整串必豁免；
    ② sq `pikat (3) dhe (4)`：复数形锚点 + `dhe` 连接；
    ③ sq 区间形 `pikat (2) deri (7)`；
    ④ 负向控制：无款词锚点的真列举，即使带连接词也照计。
    """
    mod = _load_mod("p132flect")
    if mod._got_items("Točki (1) in (2) člena 5 se združita v točko (1)") != []:
        return False
    if mod._got_items("hiqen pikat (3) dhe (4); pika origjinale (5) bëhet "
                      "pika (3)") != []:
        return False
    if mod._got_items("trajtimi i përcaktuar në Nenin 78, pikat (2) deri (7), "
                      "të këtyre rregullave") != []:
        return False
    if mod._got_items("podle točk (6) in (8) tega člena") != []:
        return False
    if mod._got_items("the following apply: (1) item A in (2) item B") != [1, 2]:
        return False
    if mod._got_items("(1) prva točka in (2) druga točka") != [1, 2]:
        return False
    return True


def _check_ref_words():
    """v1.9（REG366/323 回流）：款词补录后的引用豁免与真列举负控。

    ① ca `lletra (2)`、it `punto (2)`、de `Buchstabe (2)`、
       sw `aya ya (2)` 均为条文引用，不计入列举序列；
    ② 负向控制：真列举（冒号/句号收束）照计；
    ③ 负向控制：款词后接冒号再接 `(1)`（如 `punto: (1)`）不得整块豁免。
    """
    mod = _load_mod("p132words")
    if mod._got_items("Els informes esmentats a la lletra (2) de l’apartat "
                      "anterior han de constar") != []:
        return False
    if mod._got_items("Le relazioni di cui al punto (2) del comma precedente") != []:
        return False
    if mod._got_items("Die unter Buchstabe (2) des vorstehenden Absatzes "
                      "genannten Berichte") != []:
        return False
    if mod._got_items("Kwa kemikali zilizotajwa katika kifungu cha pili, "
                      "aya ya (2), cha kifungu hiki") != []:
        return False
    if mod._got_items("the following apply: (1) item A, (2) item B") != [1, 2]:
        return False
    if mod._got_items("dokumente të paraqitura në pikat (1), (2) dhe (3)") != []:
        return False
    return True


def _check_glued_citation():
    """v2.0（REG56/265/295 回流）：紧贴式引注 / 区间连接词 / 紧贴枚举负控。

    ① `Article 3(1)(1)` 两处紧贴 `(1)` 均为引注，列举项从 `mean: (1)` 起算；
    ② `items (1) through (10)` 整串豁免；
    ③ 负向控制：`(4)(5)(6)` 紧贴枚举照计（勿把枚举当引注）；
    ④ 负向控制：`items: (1) a, (2) b` 真列举照计。
    """
    mod = _load_mod("p132glued")
    if mod._got_items("referred to in Article 3(1)(1) of these Rules mean: "
                      "(1) animals born and raised") != [1]:
        return False
    if mod._got_items("goods listed in items (1) through (10) above.") != []:
        return False
    if mod._got_items("Maddə 78(2) ilə (7) arasında nəzərdə tutulan tədbirlər") != []:
        return False
    if mod._got_items("(4) aaa (5) bbb (6) ccc") != [4, 5, 6]:
        return False
    if mod._got_items("items:(4)(5)(6) as follows") != [4, 5, 6]:
        return False
    if mod._got_items("the items: (1) alpha, (2) beta") != [1, 2]:
        return False
    return True


def _check_ref_bare_article():
    """v2.1（REG443 回流）：「第N条（M）」省略形的（M）判引用、跳过纯引用块。"""
    mod = _load_mod("p132bare")
    z = ("（四）拟变更产品委托生产关系发生改变的，国产产品应当按照本管理规定"
         "第二十七条（三）的要求，对变化的委托生产关系进行确认。")
    marks = list(mod._ZH_ITEM.finditer(z))
    ref_flag = [mod._is_ref(z, m) for m in marks]
    if ref_flag != [False, True]:
        return False
    if not mod._aligned(z, marks, [4]):
        return False
    bare = "（二）项目概况；（三）备案材料。"
    if mod._is_ref(bare, list(mod._ZH_ITEM.finditer(bare))[0]):
        return False
    return True



def _check_expand_v22():
    """v2.2（存量回流 2026-12-22）：脚本词干引用、区间引注、全角变体与目级全量序列。

    ① 脚本词干前置引用：ar/he/ru/hy/ka/hi/bn/si/ta/th/CJK 的「款词/条词 (N)」不计入；
    ② 引用串扩连接词：si `(3) සහ (4) කරුණු`、ta `(3), (4) உறுப்புகளில்` 整串豁免；
    ③ 区间引注 `(1) 至 (3)` / `(1)-(5)` / `(1) से (5)` 整段豁免；
    ④ 全角变体作第二解释：译语只写全角 `（1）（2）` 必须放行；半角为主时不被全角双计；
    ⑤ 母版目级数字 `（1）` 与款级中文标记合并的全量序列解释；
    ⑥ `_LETTER` 词界前瞻：词尾括号缀 `juan(a)` 不误判为字母形；
    ⑦ 负向控制：真列举 `(1) a, (2) b` 照计；无款词锚点的 `(3)` 照计。
    """
    mod = _load_mod("p132exp")
    # ① 脚本词干前置引用
    for s in ("وفقاً للفقرة (3) من المادة 5",
              "האמור בסעיף (3) לחוק",
              "согласно пункту (3) статьи 5",
              "համաձայն կետ (3)-ի",
              "პუნქტის (3) მიხედვით",
              "खंड (3) के अनुसार",
              "ধারা (3) অনুযায়ী",
              "වගන්තිය (3) අනුව",
              "பிரிவு (3) இன் படி",
              "ตามมาตรา (3) แห่งกฎหมาย"):
        if mod._got_items(s) != []:
            return False
    # ② 引用串扩连接词（si/ta 实证形）
    if mod._got_items("වගන්තිය 15 හි (3) සහ (4) කරුණු නිසා") != []:
        return False
    if mod._got_items("பிரிவு 15 இன் (3), (4) உறுப்புகளில் குறிப்பிட்ட") != []:
        return False
    # ③ 区间引注（含 CJK/Indic 写法）
    if mod._got_items("按照第(1)至(3)项的规定执行") != []:
        return False
    if mod._got_items("items (1)-(5) of this Annex shall apply") != []:
        return False
    if mod._got_items("धारा (1) से (5) तक के प्रावधान") != []:
        return False
    # ④ 全角变体第二解释（不能直接转半角造成双计）
    z = "（一）甲项；（二）乙项。"
    marks = list(mod._ZH_ITEM.finditer(z))
    if not mod._passes(z, marks, "（1）甲项；（2）乙项。"):
        return False
    if not mod._passes(z, marks, "(1) 甲项；（2）乙项。"):
        return False
    if mod._passes(z, marks, "(1) 甲项；（2）乙项；（3）丙项。"):
        return False
    # ⑤ 目级数字合并全量序列
    b2 = "（一）甲：（1）子一；（2）子二；（二）乙：（1）子三。"
    if not mod._aligned(b2, list(mod._ZH_ITEM.finditer(b2)), [1, 1, 2, 2, 1]):
        return False
    # ⑥ 词界前瞻
    if mod._LETTER.findall("juan(a) 及 (A) 项") != ["A"]:
        return False
    # ⑦ 负向控制
    if mod._got_items("the following apply: (1) item A, (2) item B") != [1, 2]:
        return False
    if mod._got_items("see page (3) above for details") != [3]:
        return False
    if mod._raw_items("a (1) b (2) c") != [1, 2]:
        return False
    return True


def _check_expand_v23():
    """v2.3（存量回流续批）：泰语 อนุ、乌克兰语 та、乌尔都语 سے。"""
    mod = _load_mod("p132exp")
    # 泰语 อนุ 锚点与引用串
    if mod._got_items("ตามกรณีในข้อ 15 อนุ (3) และอนุ (4) ของมาตรการนี้") != []:
        return False
    # 乌克兰语 та 连接引用串
    if mod._got_items("зазначених у підпунктах (1), (2), (3) та (4) цієї статті") != []:
        return False
    # 乌尔都语 سے 区间引注
    if mod._got_items("جو مذکورہ (1) سے (3) کی دوائیں بیچے") != []:
        return False
    # 负向：无锚点真列举照计
    if mod._got_items("the following apply: (1) item A, (2) item B") != [1, 2]:
        return False
    if mod._got_items("(1), (2), (3) та (4)") != [1, 2, 3, 4]:
        return False
    return True

if __name__ == "__main__":
    if not _check_seq_layer():
        print("FAIL P132 序列映射层断言失败")
        raise SystemExit(1)
    if not _check_ref_exempt():
        print("FAIL P132 款引用形豁免断言失败")
        raise SystemExit(1)
    if not _check_ref_only_skip():
        print("FAIL P132 纯引用块跳过断言失败")
        raise SystemExit(1)
    if not _check_ref_pre_exempt():
        print("FAIL P132 前置款词引用形豁免断言失败")
        raise SystemExit(1)
    if not _check_mixed_ref_dual():
        print("FAIL P132 混排块引用号双解释断言失败")
        raise SystemExit(1)
    if not _check_ref_series():
        print("FAIL P132 引用串整串豁免断言失败")
        raise SystemExit(1)
    if not _check_ref_flection():
        print("FAIL P132 款词屈折形/连接词断言失败")
        raise SystemExit(1)
    if not _check_ref_words():
        print("FAIL P132 新款词豁免断言失败")
        raise SystemExit(1)
    if not _check_ref_bare_article():
        print("FAIL P132 bare article ref assertion")
        raise SystemExit(1)
    if not _check_expand_v22():
        print("FAIL P132 存量回流断言失败")
        raise SystemExit(1)
    if not _check_expand_v23():
        print("FAIL P132 存量回流 v2.3 断言失败")
        raise SystemExit(1)
    if not _check_glued_citation():
        print("FAIL P132 紧贴引注断言失败")
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P132", mutate,
         "母版（一）（二）款项在译语写成 (1)(b)：项数/字母形替换报红",
         "regulation"),
        ("P132", mutate_restart_mirror,
         "母版逐款重启号而译语连号：顺序与母版形状不符报红",
         "regulation"),
    ]))
