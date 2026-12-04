"""L2-1 网页抓取：抓一个列表页，解析成结构化数据，存 CSV。

目标站点：https://quotes.toscrape.com/
  这是 Scrapy 官方提供的专门给爬虫练习用的站点，允许抓取，不会封你。

【需求】
  1. 抓前 N 页（默认 2 页），每页解析出：名言内容、作者、标签
  2. 存成 qoutes.csv，用 utf-8-sig 编码（不然 Excel 打开是乱码）
  3. 必须带 User-Agent、timeout、失败重试 1 次、每次请求间隔 1 秒
  4. 断网 / 网址写错 → 提示「获取失败」，不抛一屏红字
  5. 请求之间 sleep，不要打人家服务器

【验收】
  [ ] 连跑 3 次都能存出 >= 10 行数据
  [ ] 把 --url 改成一个不存在的域名，程序给出友好提示，退出码非 0
  [ ] CSV 用 Excel 打开中文不乱码、一条记录一行

【运行】
  cd /d D:/代码/practice/03_web_scrape
  python main.py
  python main.py --pages 5

依赖（你机器上已装，不用重复装）：
  pip install requests lxml

【这一关真正在练什么】
  外部世界不可靠。你要假设「每一次请求都可能失败」，
  并且让程序在失败时还能给出有用的信息，而不是崩掉。

【升级路线】
  本文件用 requests + lxml，是最小可用方案。
  数据量上万、要并发时再换 httpx(async) + parsel，或直接上 Scrapy。
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from lxml import html

BASE_URL = "https://quotes.toscrape.com"
OUTPUT = Path(__file__).with_name("quotes.csv")

# 不带 UA 的请求会被很多站点直接拒绝（403）。
# 这里写清楚身份，是爬虫的基本礼貌，也避免被当成恶意流量。
HEADERS = {
    "User-Agent": "practice-scraper/1.0 (learning project; contact: your@email.com)",
    "Accept-Language": "en,zh-CN;q=0.9",
}


def fetch(url: str, *, retries: int = 1, timeout: float = 10.0) -> str | None:
    """下载一个页面。

    Args:
        url: 目标地址。
        retries: 失败后重试次数（不含首次）。
        timeout: 单次请求超时秒数。

    Returns:
        页面 HTML 文本；全部尝试失败时返回 None。
    """
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
            # 4xx/5xx 不会抛异常，必须自己检查
            resp.raise_for_status()
            # 让 requests 按 HTML 里声明的编码解码，中文站才不会乱码
            resp.encoding = resp.apparent_encoding or resp.encoding
            return resp.text
        except requests.RequestException as exc:
            if attempt < retries:
                wait = 2 * (attempt + 1)
                print(f"[重试] {url} 第 {attempt + 1} 次失败（{exc}），{wait} 秒后重试")
                time.sleep(wait)
            else:
                print(f"[失败] 无法获取 {url}：{exc}")
    return None


def parse_page(html_text: str) -> list[dict[str, str]]:
    """从一页 HTML 里解析出所有名言。

    Args:
        html_text: 页面源码。

    Returns:
        每条形如 {"text": ..., "author": ..., "tags": "a, b"} 的列表。
    """
    tree = html.fromstring(html_text)
    items: list[dict[str, str]] = []

    # XPath 里的 class 用 contains(@class, 'x') 最稳，
    # 因为元素可能有多个 class（class="quote tag-x"），写 = 会漏。
    for node in tree.xpath("//div[contains(@class, 'quote')]"):
        text_nodes = node.xpath(".//span[contains(@class, 'text')]/text()")
        author_nodes = node.xpath(".//small[contains(@class, 'author')]/text()")
        tag_nodes = node.xpath(".//a[contains(@class, 'tag')]/text()")

        if not text_nodes:
            continue  # 结构变了就跳过，而不是让整页崩掉

        items.append(
            {
                "text": text_nodes[0].strip().strip("“”\""),
                "author": author_nodes[0].strip() if author_nodes else "未知",
                "tags": ", ".join(t.strip() for t in tag_nodes),
            }
        )

    return items


def find_next_page(html_text: str, current_url: str) -> str | None:
    """找出「下一页」的绝对地址。

    Args:
        html_text: 当前页源码。
        current_url: 当前页地址，用于把相对链接补全。

    Returns:
        下一页绝对 URL；没有下一页返回 None。
    """
    tree = html.fromstring(html_text)
    links = tree.xpath("//li[contains(@class, 'next')]/a/@href")
    return urljoin(current_url, links[0]) if links else None


def save_csv(rows: list[dict[str, str]], path: Path) -> None:
    """写入 CSV。

    Args:
        rows: 解析出的记录。
        path: 输出路径。

    Returns:
        None
    """
    # utf-8-sig 会写 BOM，Excel 双击打开中文才不乱码。
    # newline="" 是 csv 模块的硬性要求，否则 Windows 上每行之间会多一个空行。
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "author", "tags"])
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="抓取 quotes.toscrape.com 并存成 CSV")
    parser.add_argument("--pages", type=int, default=2, help="抓几页，默认 2")
    parser.add_argument("--url", default=BASE_URL, help="起始地址")
    parser.add_argument("--out", default=str(OUTPUT), help="输出 CSV 路径")
    parser.add_argument("--delay", type=float, default=1.0, help="每页间隔秒数")
    args = parser.parse_args(argv)

    url: str | None = args.url
    all_rows: list[dict[str, str]] = []
    page_no = 0

    while url and page_no < args.pages:
        page_no += 1
        print(f"正在抓第 {page_no} 页：{url}")

        html_text = fetch(url)
        if html_text is None:
            # 第一页就失败 → 整个任务没意义，直接退出
            if page_no == 1:
                print("第一页就没抓到，检查网络或网址后重试")
                return 1
            print("中途失败，保留已抓到的数据")
            break

        rows = parse_page(html_text)
        all_rows.extend(rows)
        print(f"  解析到 {len(rows)} 条")

        url = find_next_page(html_text, url)
        if page_no < args.pages and url:
            time.sleep(args.delay)  # 限速，别把人家服务器打挂

    if not all_rows:
        print("没有解析到任何数据。站点结构可能变了，先手动打开页面看看。")
        return 1

    out_path = Path(args.out)
    save_csv(all_rows, out_path)
    print(f"\n共 {len(all_rows)} 条，已保存到 {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
