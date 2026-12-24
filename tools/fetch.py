#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用无头 Chromium 取页面正文，存成纯文本。

部分文献站（人人文库等）前有长亭雷池 WAF，curl 只拿到拦截页；学佛网一类则挡裸 UA。
本脚本走真浏览器，落盘纯文本，供后续解析。

用法：python3 tools/fetch.py <url> [out.txt] [--wait 秒]
"""
import sys
import pathlib

from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    url = sys.argv[1]
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    wait = 6
    for i, a in enumerate(sys.argv):
        if a == "--wait":
            wait = float(sys.argv[i + 1])
    if out is None:
        out = pathlib.Path("page.txt")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/local/bin/chromium", args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 1600},
                                  locale="zh-CN", user_agent=UA)
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(int(wait * 1000))
        print("TITLE:", page.title())
        out.write_text(page.inner_text("body"), encoding="utf-8")
        print("SAVED:", out, out.stat().st_size, "bytes")
        browser.close()


if __name__ == "__main__":
    main()
