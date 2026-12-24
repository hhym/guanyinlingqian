#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 guanyin-lingke-32.json 注入单页模板，生成可离线双击的 lingke.html。

用法：python3 tools/build_lingke.py
"""
import base64, json, re, pathlib
try:
    from opencc import OpenCC
    _cc = OpenCC("t2s")
    def t2s(x): return _cc.convert(x)
except Exception:
    def t2s(x): return x

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_F = ROOT / "data/series/guanyin-lingke-32.json"
SRC_F = ROOT / "data/sources.json"
TPL = ROOT / "src/lingke.template.html"
COINS = ROOT / "data/coins"
OUT = ROOT / "lingke.html"

CN = "一二三四五六七八九十"


def cn_num(n: int) -> str:
    if n <= 10:
        return CN[n - 1]
    if n < 20:
        return "十" + CN[n - 11]
    t, o = divmod(n, 10)
    return CN[t - 1] + "十" + (CN[o - 1] if o else "")


SKIN_META = [
    ("banliang", "秦半兩", "秦篆「半兩」，無內外郭、孔大肉薄", "秦半两", "秦篆「半两」，无内外郭、孔大肉薄"),
    ("wuzhu",    "漢五銖", "漢篆「五銖」，外郭周正、穿上橫文", "汉五铢", "汉篆「五铢」，外郭周正、穿上横文"),
    ("kaiyuan",  "開元通寶", "唐武德四年始鑄，隸書四字對讀", "开元通宝", "唐武德四年始铸，隶书四字对读"),
    ("songyuan", "宋元通寶", "宋初倣開元式，隸書，背多有月紋", "宋元通宝", "宋初仿开元式，隶书，背多有月纹"),
    ("yongle",   "永樂通寶", "明永樂六年鑄，楷書，行於海外", "永乐通宝", "明永乐六年铸，楷书，行于海外"),
]


def data_uri(path: pathlib.Path) -> str:
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode()


def coins_payload() -> list:
    out = []
    for sid, name, note, name_s, note_s in SKIN_META:
        f, b = COINS / (sid + ".webp"), COINS / ("back_" + sid + ".webp")
        assert f.exists() and b.exists(), "缺钱样素材：%s" % sid
        out.append({"id": sid, "name": name, "note": note,
                    "nameS": name_s, "noteS": note_s,
                    "front": data_uri(f), "back": data_uri(b)})
    return out


def main():
    series = json.loads(DATA_F.read_text(encoding="utf-8"))
    sources = json.loads(SRC_F.read_text(encoding="utf-8"))["sources"]
    out = []
    for e in series["entries"]:
        src = sources.get(e.get("source", ""), {})
        out.append({
            "no": e["no"],
            "label": "第%s課" % cn_num(e["no"]),
            "labelS": "第%s课" % cn_num(e["no"]),
            "name": e["allusion"],
            "nameS": e.get("allusion_simplified") or t2s(e["allusion"]),
            "grade": e["grade"],
            "hex": e["hexagram"],
            "poem": e["poem"],
            "poemS": e.get("poem_simplified") or [t2s(l) for l in e["poem"]],
            "judge": e["meaning"],
            "judgeS": e.get("meaning_simplified") or t2s(e["meaning"]),
            "notes": e.get("editorial_notes") or [],
            "notesS": e.get("editorial_notes_simplified") or [t2s(n) for n in (e.get("editorial_notes") or [])],
            "srcText": src.get("citation", e.get("source", "")),
        })
    meta = {"title": "觀音靈課 · 五錢擲卦（三十二感應課）", "count": len(out)}
    tpl = TPL.read_text(encoding="utf-8")
    coins = coins_payload()
    html = (tpl
            .replace("__DATA__", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
            .replace("__COINS__", json.dumps(coins, ensure_ascii=False, separators=(",", ":")))
            .replace("__META__", json.dumps(meta, ensure_ascii=False)))
    assert "__DATA__" not in html and "__META__" not in html and "__COINS__" not in html
    assert len(coins) == 5, "钱样须五种"
    # 自检：32 课卦象齐全、无重复
    hexes = [x["hex"] for x in out]
    assert len(hexes) == 32 and len(set(hexes)) == 32, "卦象不齐或有重复"
    assert all(re.fullmatch(r"[金木水火土○]{5}", h) for h in hexes), "卦象字符异常"
    OUT.write_text(html, encoding="utf-8")
    print("已生成 lingke.html（%.1f KB，%d 课）" % (len(html.encode()) / 1024, len(out)))


if __name__ == "__main__":
    main()
