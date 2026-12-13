#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 Word 文稿《灵签 1—100 签 白话翻译对照大全》转成 series JSON。

用法：python3 tools/import_guanyin_docx.py /path/to/灵签1-100签白话翻译对照大全.docx
输出：data/series/guanyin-liutong-100.json

文稿结构（每签）：
    第八十四签　下签　未宫　典故：庄子试妻
    <签诗四句>
    【诗意】…
    【解曰】…
    【圣意】家宅：祈福　自身：…
    【白话大意】…
    【提醒】…
文末另有「签号速查表」，用于交叉校验签号、等第与首句。
"""
import json
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "series" / "guanyin-liutong-100.json"

HEAD_RE = re.compile(
    r"^第(?P<num>[一二三四五六七八九十百零〇]+)签"
    r"(?:[　 ]*(?P<grade>[上中下])签)?"
    r"(?:[　 ]*(?P<palace>[子丑寅卯辰巳午未申酉戌亥])宫)?"
    r"(?:[　 ]*典故[：:](?P<allusion>.+))?$"
)
CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9}


def cn_to_int(text):
    """一 → 1，十 → 10，二十一 → 21，一百 → 100。"""
    if "百" in text:
        left, _, right = text.partition("百")
        hundreds = CN_DIGITS.get(left, 1) if left else 1
        rest = 0
        if right:
            rest = cn_to_int(right) if right != "十" else 10
        return hundreds * 100 + rest
    if "十" in text:
        left, _, right = text.partition("十")
        tens = CN_DIGITS.get(left, 1) if left else 1
        ones = CN_DIGITS.get(right, 0) if right else 0
        return tens * 10 + ones
    value = 0
    for ch in text:
        value = value * 10 + CN_DIGITS[ch]
    return value


def int_to_cn(value):
    digits = "零一二三四五六七八九"
    if value == 100:
        return "一百"
    if value < 10:
        return digits[value]
    tens, ones = divmod(value, 10)
    head = "" if tens == 1 else digits[tens]
    return head + "十" + (digits[ones] if ones else "")


def load_paragraphs(docx_path):
    with zipfile.ZipFile(docx_path) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    paras = []
    for block in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        text = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", block, re.S))
        text = text.replace("\u00a0", " ").strip()
        if text:
            paras.append(text)
    return paras


def parse_intents(line):
    body = line.split("】", 1)[1] if "】" in line else line
    items = []
    for chunk in re.split(r"[\u3000\s]+", body.strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "：" in chunk or ":" in chunk:
            topic, _, reading = re.split(r"([：:])", chunk, maxsplit=1)[0], None, chunk
            topic, _, reading = chunk.partition("：") if "：" in chunk else chunk.partition(":")
            items.append({"topic": topic.strip(), "reading": reading.strip()})
        else:
            if items:
                items[-1]["reading"] += chunk
            else:
                items.append({"topic": "", "reading": chunk})
    return items


def parse_entries(paras):
    heads = [(i, m) for i, p in enumerate(paras) if (m := HEAD_RE.match(p))]
    entries = []
    for idx, (pos, match) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(paras)
        block = []
        for line in paras[pos + 1:end]:
            if re.match(r"^第\s*\d+\s*[—\-–]\s*\d+\s*签$", line):
                break
            if line.startswith("附："):
                break
            block.append(line)
        poem, rest = [], []
        for line in block:
            if line.startswith("【"):
                rest.append(line)
            elif not rest:
                poem.append(line)
            else:
                rest[-1] += line  # 续行并入上一条
        fields = {}
        for line in rest:
            key, _, value = line.partition("】")
            fields[key.lstrip("【").strip()] = value.strip()

        parsed_no = cn_to_int(match.group("num"))
        no = idx + 1  # 以文稿顺序为准；标题签号仅作校核
        entry = {
            "no": no,
            "no_label": "第" + match.group("num") + "签",
            "grade": (match.group("grade") or "") + "签",
            "palace": (match.group("palace") or "") + "宫" if match.group("palace") else "",
            "allusion": match.group("allusion") or "",
            "poem": poem,
            "meaning": fields.get("诗意", ""),
            "explanation": fields.get("解曰", ""),
            "intents": parse_intents("【圣意】" + fields["圣意"]) if fields.get("圣意") else [],
            "gist": fields.get("白话大意", ""),
            "tip": fields.get("提醒", ""),
            "source": "user-docx-guanyin",
        }
        missing = [k for k, v in (("诗意", entry["meaning"]), ("解曰", entry["explanation"]),
                                 ("圣意", entry["intents"]), ("白话大意", entry["gist"]),
                                 ("提醒", entry["tip"])) if not v]
        if missing:
            entry["missing_fields"] = missing
        if parsed_no != no:
            entry["title_typo"] = f"标题作「第{match.group('num')}签」，按签序订正为第{no}签"
            entry["no_label"] = "第" + int_to_cn(no) + "签"
        entries.append(entry)
    return entries, heads


def parse_index(paras):
    """解析文末「签号速查表」：签号 / 等第 / 首句，双栏排列。"""
    table = {}
    for i, line in enumerate(paras):
        if re.fullmatch(r"\d{1,3}", line) and i + 2 < len(paras):
            grade, first = paras[i + 1], paras[i + 2]
            if re.fullmatch(r"[上中下]签", grade):
                no = int(line)
                if 1 <= no <= 100 and no not in table:
                    table[no] = (grade, first)
    return table


def main():
    if len(sys.argv) < 2:
        sys.exit("用法：python3 tools/import_guanyin_docx.py <docx>")
    docx = pathlib.Path(sys.argv[1])
    paras = load_paragraphs(docx)
    entries, _ = parse_entries(paras)
    index = parse_index(paras)

    # 交叉校验：签号连续、等第与首句一致
    problems = []
    nums = [e["no"] for e in entries]
    if nums != list(range(1, 101)):
        problems.append(f"签号不连续：{nums[:5]}…{nums[-5:]}")
    for e in entries:
        ref = index.get(e["no"])
        if ref:
            grade, first = ref
            if grade != e["grade"]:
                problems.append(f"第{e['no']}签等第不符：正文 {e['grade']} vs 速查表 {grade}")
            if e["poem"] and first.replace(" ", "") not in e["poem"][0].replace(" ", ""):
                problems.append(f"第{e['no']}签首句不符：{e['poem'][0]} vs {first}")
        else:
            problems.append(f"第{e['no']}签未在速查表中")

    series = {
        "schema": "bixia-lingqian/series@1",
        "id": "guanyin-liutong-100",
        "title": "觀音靈簽",
        "title_simplified": "观音灵签",
        "deity": "觀世音菩薩",
        "deity_simplified": "观世音菩萨",
        "deity_full": "南無大慈大悲觀世音菩薩",
        "deity_full_simplified": "南无大慈大悲观世音菩萨",
        "site": "流通本（非特定宮廟）",
        "site_simplified": "流通本（非特定宫庙）",
        "edition": "觀音靈簽流通本，一百簽",
        "edition_simplified": "观音灵签流通本，一百签",
        "block": "",
        "holders": "據用戶提供 Word 文稿《靈簽 1—100 簽白話翻譯對照大全》轉錄",
        "holders_simplified": "据用户提供 Word 文稿《灵签 1—100 签白话翻译对照大全》转录",
        "extent": {
            "total_signs": 100,
            "verified_entries": len(entries),
            "lowest_known_number": 100,
            "note": "第一百簽原文標題誤作「第十十簽」，已按簽序訂正。第八十四、九十、九十一、一百簽原書缺「聖意」項。",
            "note_simplified": "第一百签原文标题误作「第十十签」，已按签序订正。第八十四、九十、九十一、一百签原书缺「圣意」项。",
        },
        "grades": ["上签", "中签", "下签"],
        "provenance": {
            "primary": "user-docx-guanyin",
            "transcription": "依用户提供的 Word 文稿逐签转录，字段对应：诗意→meaning，解曰→explanation，圣意→intents，白话大意→gist，提醒→tip",
            "collation": "签号、等第、首句已与文稿文末「签号速查表」逐条交叉校验",
        },
        "entries": entries,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(series, ensure_ascii=False, indent=2), encoding="utf-8")

    from collections import Counter
    dist = Counter(e["grade"] for e in entries)
    print(f"写入 {OUT.relative_to(ROOT)}：{len(entries)} 签")
    print("等第分布：", dict(dist))
    print("缺项：", {e["no"]: e["missing_fields"] for e in entries if e.get("missing_fields")})
    if problems:
        print("校验问题：")
        for p in problems:
            print("  -", p)
    else:
        print("校验通过：签号连续、等第与首句均与速查表一致")


if __name__ == "__main__":
    main()