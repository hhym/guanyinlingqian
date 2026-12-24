#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由《观世音菩萨感应灵课》排印本正文生成 data/series/guanyin-lingke-32.json。

底本：学佛网所刊排印本全文（自述依明万历二十年影印本排印，依弘化社翻印台湾版略校）
      http://www.xuefo.net/nr/article20/196259.html
校本：1932 年石印本 PDF 前五页预览 OCR（正文止于第十一卦）
      https://www.renrendoc.com/p-59449263.html

先取文本（两站均有反爬，走 tools/fetch.py）：
    python3 tools/fetch.py "http://www.xuefo.net/nr/article20/196259.html" /tmp/lingke-xuefo.txt
    python3 tools/fetch.py "https://www.renrendoc.com/p-59449263.html" /tmp/lingke-shiyin.txt
再生成：
    python3 tools/import_lingke.py /tmp/lingke-xuefo.txt [/tmp/lingke-shiyin.txt]
"""
import json
import pathlib
import re
import sys

import opencc

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "series" / "guanyin-lingke-32.json"
S2T = opencc.OpenCC("s2t")

CN = "一二三四五六七八九十"
NOUN = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三",
        "十四", "十五", "十六", "十七", "十八", "十九", "二十", "二十一", "二十二", "二十三",
        "二十四", "二十五", "二十六", "二十七", "二十八", "二十九", "三十", "三十一", "三十二"]

# 石印本（1932）与排印本卦名不同者
SHIYIN_NAME = {1: "升进卦", 2: "从革卦", 3: "曲直卦", 4: "润下卦", 5: "炎火卦", 6: "稼穑卦",
               7: "进远卦", 8: "得助卦", 9: "获安卦", 10: "随心卦", 11: "百达卦"}

# 石印本与排印本字句异文（仅前十一卦可得），一律不改字、两通并录
VARIANTS = {
    4: "石印本作「难求获宝珠」「所求百事不成」，底本作「滩边获宝多」「所求百事可成」；两通并录，未改字。",
    5: "石印本作「烈火不可当」「争讼文书滞，时间有小殃」，底本作「烈火不可挡」「官司多不利，目下有灾殃」；两通并录，未改字。",
    6: "石印本作「病者难得痊瘥」「且需谨慎」，底本作「痊愈」「切需谨慎」；两通并录，未改字。",
    7: "石印本作「在外必有食衣」，底本作「在处必有食衣」；两通并录，未改字。",
    8: "石印本作「贵人相助力」，底本作「朱紫相助力」；两通并录，未改字。",
}


def parse_base(text):
    """抓出三十二卦：卦名、等第、五钱卦象、卦辞四句、断曰八句。"""
    i = text.find("第一《升进卦")
    if i < 0:
        sys.exit("底本文本中找不到「第一《升进卦」，确认抓取是否被拦截")
    body = text[i:]
    pat = r"第([一二三四五六七八九十]+)\s*《([^》]*?)卦●([^》]*?)》"
    hits = [(m.start(), m.group(2) + "卦", m.group(3)) for m in re.finditer(pat, body)]
    if len(hits) != 32:
        sys.exit(f"解析到 {len(hits)} 卦，应为 32 卦")
    out = []
    for k, (pos, name, grade) in enumerate(hits):
        end = hits[k + 1][0] if k + 1 < len(hits) else len(body)
        seg = body[pos:end].split("》", 1)[1]
        lines = [x.strip() for x in seg.split("\n") if x.strip()]
        out.append({
            "no": k + 1,
            "name": name,
            "grade": grade.strip(),
            "hexagram": lines[0],
            "poem": [x for x in re.split(r"[。]", lines[1]) if x.strip()],
            "judge": [x for x in re.split(r"[。]", lines[2] + lines[3]) if x.strip()],
        })
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    base = parse_base(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))

    # 卦象自检：32 种五位字／幕组合应两两不同
    sig = ["".join("1" if c != "○" else "0" for c in b["hexagram"]) for b in base]
    if len(set(sig)) != 32:
        sys.exit("卦象有重复，底本解析有误")

    entries = []
    for b in base:
        n, notes = b["no"], []
        name = b["name"]
        if n in SHIYIN_NAME and SHIYIN_NAME[n] != name:
            if n == 6:
                name = "稼穑卦"
                notes.append("底本作「进穑卦」，据石印本作「稼穑卦」，并《尚书·洪范》"
                             "「土爰稼穑」五行正名改；与他卦「从革／曲直／润下／炎火」同属五行别名一条。")
            else:
                notes.append(f"底本作「{name}」，石印本（1932 石印明万历本）作「{SHIYIN_NAME[n]}」；二名两通，未改字。")
        if n in VARIANTS:
            notes.append(VARIANTS[n])
        poem = [p.strip() + "。" for p in b["poem"]]
        judge = "。".join(b["judge"]) + "。"
        entries.append({
            "no": n,
            "no_label": "第" + NOUN[n - 1] + "卦",
            "grade": b["grade"],
            "allusion": name,
            "hexagram": b["hexagram"],
            "poem": [S2T.convert(x) for x in poem],
            "poem_simplified": poem,
            "meaning": S2T.convert(judge),
            "meaning_simplified": judge,
            "source": "lingke-xuefo",
            "editorial_notes": [S2T.convert(x) for x in notes],
            "editorial_notes_simplified": notes,
        })

    series = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    series["entries"] = entries
    OUT.write_text(json.dumps(series, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    grade_count = {}
    for e in entries:
        grade_count[e["grade"]] = grade_count.get(e["grade"], 0) + 1
    print(f"已写入 {OUT.relative_to(ROOT)}：{len(entries)} 卦，等第 {grade_count}")


if __name__ == "__main__":
    main()
