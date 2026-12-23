# -*- coding: utf-8 -*-
"""自检：R27 —— 正向控制臂（mode=green）

官方尺 48 语标题本来都不带中国锚点（基线红 48 条），故走 green 臂：
注入「每语标题都补上本语中国词形」后必须归零、还原后回到基线条数。
本臂同时守住词表本身——某语词形若被写坏（如 sr 漏 `кина`），归零就做不到。
"""
import importlib.util
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_ROOT = next(p for p in Path(__file__).resolve().parents
             if (p / "submission-kit" / "plugins").exists())
PLUG = (_ROOT / "submission-kit" / "plugins"
        / "frontmatter-reg-title-anchor.py")
spec = importlib.util.spec_from_file_location("anchor", str(PLUG))
anchor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(anchor)


# REG374 回流 v9：da/no 的形容词形 `kinesisk` 是新补的中国锚点词形。
# 这两语硬编码注入 `kinesisk`（而非 forms[0]=`kina`）：插件若漏收该词形，
# 注入后 da/no 仍红 → 臂 FAIL，从而锁死新词形不被后续误删。其余语向仍取
# forms[0]，保持原臂覆盖不变。
_PIN = {"da": "kinesisk", "no": "kinesisk",
        # REG388：es 标题形容词形 `chino`；插件漏收则注入后仍红 → 臂 FAIL
        "es": "chino",
        # REG400：ca 标题形容词形 `xinès`，插件若漏收 `xin` 则注入后仍红 → FAIL
        "ca": "xinès",
        # REG430：nl 标题形容词形 `Chinees`，插件漏收则注入后仍红 → FAIL
        "nl": "Chinees",
        # REG442：ms 标题国名形 `Cina`（马来语规范形），插件漏收 cina 则注入后仍红 → FAIL
        "ms": "Cina"}

def mutate(work):
    for lg, forms in anchor._CHINA_FORMS.items():
        try:
            p = H.lang_file(work, lg, "regulation")
        except Exception:
            continue
        t = p.read_text(encoding="utf-8")
        form = _PIN.get(lg, forms[0])
        t2 = re.sub(r'(?m)^title: ".*"$', 'title: "%s — тест"' % form,
                    t, count=1)
        if t2 != t:
            p.write_bytes(t2.encode("utf-8"))


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R27", mutate, "48 语标题全补中国锚点（基线红→绿）", "regulation", "green"),
    ]))
