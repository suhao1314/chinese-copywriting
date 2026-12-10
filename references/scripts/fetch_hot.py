#!/usr/bin/env python3
"""实时热梗/热榜抓取（只读公开页面，一次一抓，别高频）。

只在 TrendRadar、DailyHotApi、newsnow 不可用时兜底。见 references/hot-memes.md。
用法: python3 fetch_hot.py [条数，默认15]
输出每个来源 Top N + 抓取时间；某个源失败就跳过并说明，不要拿记忆补。
"""
import json, re, sys, time, urllib.request, datetime
N = int(sys.argv[1]) if len(sys.argv) > 1 else 15
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

def get(url, timeout=20):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")
    except Exception:  # python 的 TLS 偶尔被拒，退回 curl 再试一次
        import subprocess
        return subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", UA, url],
                              capture_output=True).stdout.decode("utf-8", "ignore")

def strip(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()

def baidu():
    h = get("https://top.baidu.com/board?tab=realtime")
    d = json.loads(re.search(r"<!--s-data:(.*?)-->", h, re.S).group(1))
    return [c["word"] for c in d["data"]["cards"][0]["content"]]

def bili():
    d = json.loads(get("https://api.bilibili.com/x/web-interface/popular?ps=30&pn=1"))
    return [v["title"] for v in d["data"]["list"]]

def toutiao():
    d = json.loads(get("https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"))
    return [x["Title"] for x in d["data"]]

def tophub_board(name):
    h = get("https://tophub.today/")
    for m in re.finditer(r"<span>\s*%s\s*</span>" % name, h):
        seg = h[m.start(): m.start() + 20000]
        rows = re.findall(r"<td[^>]*>\s*(\d+)\.?\s*</td>\s*<td[^>]*>.*?<a[^>]*>(.*?)</a>", seg, re.S)
        if rows:
            return [strip(t) for _, t in rows]
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "|", seg))
        items = re.findall(r"\|(\d{1,2})\| \|([^|]{2,80})\|", t)
        if items:
            return [x[1] for x in items]
    return []

def geng8():
    h = get("https://www.geng8.com/rank/")
    return re.findall(r'"name":"([^"]+)","url":"https://www\.geng8\.com/word/', h)

SRC = [
    ("百度热搜 top.baidu.com/board?tab=realtime", baidu),
    ("B站热门 api.bilibili.com/x/web-interface/popular", bili),
    ("今日头条热榜 toutiao.com/hot-event/hot-board", toutiao),
    ("微博热搜（经 tophub.today 聚合）", lambda: tophub_board("微博")),
    ("抖音热榜（经 tophub.today 聚合）", lambda: tophub_board("抖音")),
    ("快手热榜（经 tophub.today 聚合）", lambda: tophub_board("快手")),
    ("梗吧词典日榜 geng8.com/rank/", geng8),
]
print("抓取时间", datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "(Asia/Shanghai)")
for name, fn in SRC:
    print("\n##", name)
    try:
        items = fn()
        if not items:
            print("  （没解析出内容，页面结构可能变了，别拿记忆补）")
        for i, t in enumerate(items[:N], 1):
            print(f"  {i}. {t}")
    except Exception as e:
        print("  失败：", type(e).__name__, e)
    time.sleep(1)
