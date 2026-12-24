#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 guanyin-lingke-32.json 注入单页模板，生成可离线双击的 lingke.html。

用法：python3 tools/build_lingke.py
"""
import json, re, pathlib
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
OUT = ROOT / "lingke.html"

CN = "一二三四五六七八九十"


def cn_num(n: int) -> str:
    if n <= 10:
        return CN[n - 1]
    if n < 20:
        return "十" + CN[n - 11]
    t, o = divmod(n, 10)
    return CN[t - 1] + "十" + (CN[o - 1] if o else "")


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
    html = (tpl
            .replace("__DATA__", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
            .replace("__META__", json.dumps(meta, ensure_ascii=False)))
    assert "__DATA__" not in html and "__META__" not in html
    # 自检：32 课卦象齐全、无重复
    hexes = [x["hex"] for x in out]
    assert len(hexes) == 32 and len(set(hexes)) == 32, "卦象不齐或有重复"
    assert all(re.fullmatch(r"[金木水火土○]{5}", h) for h in hexes), "卦象字符异常"
    OUT.write_text(html, encoding="utf-8")
    print("已生成 lingke.html（%.1f KB，%d 课）" % (len(html.encode()) / 1024, len(out)))


if __name__ == "__main__":
    main()
