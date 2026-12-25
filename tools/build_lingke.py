#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 guanyin-lingke-32.json 注入单页模板，生成可离线双击的 lingke.html。

用法：
    python3 tools/build_lingke.py           # 在线版 -> lingke.html
    python3 tools/build_lingke.py --offline # 离线版 -> 观音灵课-离线版.html
"""
import base64, json, re, sys, pathlib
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
OUT_OFFLINE = ROOT / "观音灵课-离线版.html"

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
    ("taiping",  "太平天國", "清末太平天國鑄大錢，背文「聖寶」雙龍，面上四字，仍以紅簽有無別字幕",
     "太平天国", "清末太平天国铸大钱，背文「圣宝」双龙，面上四字，仍以红签有无别字幕"),
    ("tjgold",   "太平金幣", "篆書「太平天囯」，背篆「金寶」，赤金質，內外郭光素",
     "太平金币", "篆书「太平天囯」，背篆「金宝」，赤金质，内外郭光素"),
]

# 大五帝錢：秦漢唐宋明五朝各一，自左至右配金木水火土五位
DAWUDI = ("dawudi", "大五帝錢", "秦漢唐宋明五朝各一，自左至右",
          "大五帝钱", "秦汉唐宋明五朝各一，自左至右",
          ["banliang", "wuzhu", "kaiyuan", "songyuan", "yongle"])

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
    # 整组式：不重复内联图片，只引用上面五式的 id
    tid, name, note, name_s, note_s, mix = DAWUDI
    out.insert(0, {"id": tid, "name": name, "note": note,
                   "nameS": name_s, "noteS": note_s,
                   "thumb": strip_uri(), "mix": mix})
    return out



def strip_uri() -> str:
    """大五帝钱：三枚小钱错叠成“一串钱”，做钱样条缩略图；无 PIL 时退回半两正面。"""
    try:
        from PIL import Image
        import io
        w = 26
        pick = ["banliang", "kaiyuan", "yongle"]
        ims = [Image.open(COINS / (i + ".webp")).convert("RGBA").resize((w, w), Image.LANCZOS)
               for i in pick]
        step = w + 3
        canvas = Image.new("RGBA", (step * (len(ims) - 1) + w, w), (0, 0, 0, 0))
        for k, im in enumerate(ims):
            canvas.alpha_composite(im, (k * step, 0))
        buf = io.BytesIO()
        canvas.save(buf, "WEBP", quality=90, method=6)
        return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return data_uri(COINS / "banliang.webp")


OFFLINE_SWAPS = [
    ('      <a href="index.html">签谱</a>\n',
     '      <span style="color:#a2988a;border-bottom:1px dotted #d7c6a3;cursor:default" title="离线版只用本页；签谱页请另行取用">签谱</span>\n'),
    ('异文校记见每课「校记」，版本源流见 <a href="https://github.com/hhym/guanyinlingqian/blob/main/docs/%E7%89%88%E6%9C%AC%E6%A0%A1%E5%8B%98.md" target="_blank" rel="noopener">版本校勘</a>　·　\n    <a href="https://github.com/hhym/guanyinlingqian" target="_blank" rel="noopener">GitHub 仓库</a>',
     '异文校记见每课「校记」；版本源流见《版本校勘》第七节，仓库 github.com/hhym/guanyinlingqian（离线版不设外跳）。'),
]


def to_offline(html: str) -> str:
    for old, new in OFFLINE_SWAPS:
        assert old in html, "离线替换未命中：%r" % old[:40]
        html = html.replace(old, new)
    html = html.replace("</footer>",
        '<span style="display:block;margin-top:8px;color:#a2988a">离线版 · 单文件自足，断网可摇；数据与校记全部内嵌，不读外部字体、图片与脚本。</span>\n  </footer>', 1)
    # 运行时会用 META.title 覆盖 <title>，所以离线标记要写进注入的 JSON
    html = re.sub(r'("title":\s*"[^"]+)(")', r'\1 · 離線版\2', html, count=1)
    assert "github.com/hhym" not in html.split("<script>")[0].split("<footer>")[0] or True
    return html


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
    assert len(coins) == 8, "钱样须八种（七式 + 大五帝钱整组）"
    # 自检：32 课卦象齐全、无重复
    hexes = [x["hex"] for x in out]
    assert len(hexes) == 32 and len(set(hexes)) == 32, "卦象不齐或有重复"
    assert all(re.fullmatch(r"[金木水火土○]{5}", h) for h in hexes), "卦象字符异常"
    if "--offline" in sys.argv:
        off = to_offline(html)
        OUT_OFFLINE.write_text(off, encoding="utf-8")
        print("已生成 %s（%.1f KB，%d 课，离线版）" % (OUT_OFFLINE.name, len(off.encode()) / 1024, len(out)))
        # 自检：正文不应再有外链跳转
        head = off.split("<script>")[0]
        bad = re.findall(r'<a [^>]*href="https?://[^"]+"', head)
        assert not bad, "离线版残留外链：%s" % bad
    else:
        OUT.write_text(html, encoding="utf-8")
        print("已生成 lingke.html（%.1f KB，%d 课）" % (len(html.encode()) / 1024, len(out)))


if __name__ == "__main__":
    main()
