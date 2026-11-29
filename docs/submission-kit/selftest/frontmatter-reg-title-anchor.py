# -*- coding: utf-8 -*-
"""自检：R27 —— 法规标题须带本语「中国」锚点

R27 为 warning 提示型判据：官方样例与存量历史标题普遍未带锚点，管线基线本就
不判红，故本臂以纯函数直测为主——缺锚点判 True、带锚点判 False、未入表语向跳过。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "r27", KIT / "plugins" / "frontmatter-reg-title-anchor.py")
R27 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R27)


def _direct():
    ok = True
    # (语向, 标题, 是否缺锚点)
    cases = [
        ("id", "Peraturan tentang Persyaratan Kosmetik Impor Ekspor", True),
        ("id", "Peraturan Perlindungan Produk Indikasi Geografis Republik Rakyat Cina", False),
        ("en", "Announcement on Import Inspection Requirements", True),
        ("ja", "中国の輸出入化粧品検査検疫", False),
        ("ru", "Меры Китая по инспекции и карантину", False),
        ("ar", "إجراءات الصين للتفتيش والحجر", False),
        ("ko", "중국의 수출입 화장품 검사 검역", False),
        ("de", "China's Einfuhr und Ausfuhr Kosmetik Maßnahmen", False),
        ("vi", "Quy định của Trung Quốc về mỹ phẩm", False),
        ("cs", "Opatření Číny pro inspekci kosmetiky", False),
        ("hr", "Pravilnik Kine o inspekciji kozmetike", False),
        ("ro", "Măsurile Chinei de inspecție a cosmeticelor", False),
        ("sw", "Mambo ya Uchina ya Ukaguzi wa Vipodozi", False),
        ("be", "Меры Кітая па інспекцыі касметыкі", False),
        ("hu", "Kínába történő import szabályai", False),
        ("si", "චීන ඖෂධ ආනයන පියවර", False),
        ("sq", "Importi i barnave nga Kina", False),
        ("sr", "Правилник о увозу лекова у Кину", False),
        ("sr", "Правилник о увозу лекова у Кини", False),  # REG305 前置格
        ("ta", "சீன மருத்துவம் குறித்த விதிமுறை", False),  # REG305 形容词形
        ("ka", "სამედიცინო მოწყობილობების ექვსი მოთხოვნა ჩინეთში", False),  # REG298 位格
        ("ka", "ჩინეთი: სამედიცინო მოწყობილობების მოთხოვნები", False),  # 主格
        ("ka", "სამედიცინო მოწყობილობების მოთხოვნები", True),
        ("en", "Implementing Regulations of the PRC Law on Inspection", False),  # REG309 PRC 缩写
        ("de", "Durchführungsverordnung zum chinesischen Gesetz", False),  # REG309 形容词形
        ("fr", "Règlement de la loi chinoise sur l'inspection", False),
        ("it", "Regolamento della legge cinese sull'ispezione", False),
        ("nl", "Uitvoeringsverordening van de Chinese wet", False),
        ("pl", "Rozporządzenie wykonawcze do ustawy towarów ChRL", False),
        ("ro", "Regulamentul Legii RPC privind inspecția", False),
        ("ru", "Положение о применении Закона КНР об инспекции", False),
        ("uk", "Правила Закону КНР про інспектування", False),
        ("bg", "Правилник за Закона на КНР за инспектиране", False),
        ("be", "Правілы Закона КНР аб інспекцыі", False),
        ("ja", "中華人民共和国輸出入商品検査法実施条例", False),  # 全称繁体
        ("ko", "중화인민공화국 수출입상품검사법 실시조례", False),
        ("vi", "Quy định Luật Cộng hòa Nhân dân Trung Hoa", False),
        ("en", "Implementing Regulations on Import and Export", True),  # 真缺锚仍报红
        ("xx", "Untitled thing", False),  # 未入表语向：跳过不误报
    ]
    for lang, title, want in cases:
        got = R27.missing_anchor(lang, title)
        good = got == want
        print("  %-4s %-4s %-40s missing=%s want=%s"
              % ("OK" if good else "FAIL", lang, title[:40], got, want))
        ok &= good
    return ok


def main():
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if _direct() else "FAIL"))
    return 0 if _direct() else 1


if __name__ == "__main__":
    sys.exit(main())
