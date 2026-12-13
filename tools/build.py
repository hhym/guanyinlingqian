#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/ 下的签谱与文献源注入单文件模板，生成可离线打开的 index.html。

用法：python3 tools/build.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TEMPLATE = ROOT / "src" / "index.template.html"
OUT = ROOT / "index.html"
PLACEHOLDER = "/*__BUNDLE__*/"


def load_series():
    loaded = []
    for path in sorted((DATA / "series").glob("*.json")):
        with path.open(encoding="utf-8") as fh:
            obj = json.load(fh)
        if obj.get("schema") != "bixia-lingqian/series@1":
            sys.exit(f"schema 不符: {path}")
        if not obj.get("entries"):
            sys.exit(f"签谱无 entries: {path}")
        loaded.append(obj)
    loaded.sort(key=lambda o: (o.get("order", 99), o["id"]))
    for obj in loaded:
        print(f"  + {obj['id']}: {len(obj['entries'])} 签")
    if not loaded:
        sys.exit("data/series 下没有签谱")
    return loaded


def load_sources():
    with (DATA / "sources.json").open(encoding="utf-8") as fh:
        obj = json.load(fh)
    return obj.get("sources", {})


def main():
    print("读取签谱：")
    bundle = {"series": load_series(), "sources": load_sources()}
    payload = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in html:
        sys.exit("模板中缺少占位符")
    html = html.replace(PLACEHOLDER, payload, 1)
    OUT.write_text(html, encoding="utf-8")
    size = OUT.stat().st_size
    print(f"已生成 {OUT.relative_to(ROOT)}（{size/1024:.1f} KB，{len(bundle['series'])} 部签谱）")


if __name__ == "__main__":
    main()