#!/usr/bin/env python3
"""Scan 第*期-* directories in 100-ai-shovels and generate mobile-first index.html."""
from __future__ import annotations

import glob
import html
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote


class H1Extractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_h1 = False
        self.h1_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "h1":
            self._in_h1 = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "h1":
            self._in_h1 = False

    def handle_data(self, data: str) -> None:
        if self._in_h1:
            s = data.strip()
            if s:
                self.h1_parts.append(s)


def extract_h1(article_path: Path, fallback: str) -> str:
    raw = article_path.read_text(encoding="utf-8", errors="ignore")
    parser = H1Extractor()
    parser.feed(raw)
    title = "".join(parser.h1_parts).strip()
    return title or fallback


def url_path(rel_path: str) -> str:
    return "/".join(quote(part) for part in rel_path.split("/"))


def collect_issues(repo_root: Path) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for entry in repo_root.iterdir():
        if not entry.is_dir():
            continue
        m = re.match(r"^第(\d+)期-(.+)$", entry.name)
        if not m:
            continue
        num = int(m.group(1))
        topic = m.group(2)
        article = entry / "文章.html"
        if not article.is_file():
            continue
        title = extract_h1(article, topic)
        shovel_htmls = sorted(entry.glob("铲子-*.html"))
        shovel_rel = ""
        shovel_name = ""
        if shovel_htmls:
            shovel_rel = f"{entry.name}/{shovel_htmls[0].name}"
            shovel_name = shovel_htmls[0].stem.replace("铲子-", "", 1)
        hero = entry / "images" / "hero.jpg"
        if not hero.is_file():
            imgs = sorted((entry / "images").glob("*")) if (entry / "images").is_dir() else []
            hero = imgs[0] if imgs else Path()
        hero_rel = f"{entry.name}/images/{hero.name}" if hero.is_file() else ""
        issues.append(
            {
                "num": str(num),
                "topic": topic,
                "dir": entry.name,
                "title": title,
                "article_href": url_path(f"{entry.name}/文章.html"),
                "shovel_href": url_path(shovel_rel) if shovel_rel else "",
                "shovel_name": shovel_name,
                "hero_src": url_path(hero_rel) if hero_rel else "",
            }
        )
    issues.sort(key=lambda x: int(x["num"]), reverse=True)
    return issues


def render_html(issues: list[dict[str, str]]) -> str:
    online_count = sum(1 for i in issues if i["shovel_href"])
    cards_html = []
    for it in issues:
        num = html.escape(it["num"])
        topic = html.escape(it["topic"])
        title = html.escape(it["title"])
        article_href = it["article_href"]
        shovel_href = it["shovel_href"]
        shovel_name = html.escape(it["shovel_name"])
        if shovel_href:
            primary_btn = (
                f'<a class="btn btn-primary" href="{shovel_href}" '
                f'data-track="shovel-{num}" data-label="第{num}期-{topic}">'
                f'打开铲子 · {shovel_name}</a>'
            )
            badge = '<span class="badge badge-live">手机直用</span>'
        else:
            primary_btn = (
                f'<a class="btn btn-muted" href="{article_href}" '
                f'data-track="article-{num}" data-label="第{num}期-{topic}">'
                f'查看在线应用说明</a>'
            )
            badge = '<span class="badge badge-ext">在线应用</span>'

        cards_html.append(
            f"""      <article class="card" data-search="{num} {topic} {title} {shovel_name}">
        <div class="card-meta">
          <span class="issue-no">第 {num} 期 · {topic}</span>
          {badge}
        </div>
        <h2 class="card-title">{title}</h2>
        <div class="card-actions">
          {primary_btn}
          <a class="btn btn-ghost" href="{article_href}" data-track="article-{num}">读全文</a>
        </div>
      </article>"""
        )

    cards_block = "\n".join(cards_html)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <title>100 AI Shovels · 手机直用铲子库</title>
  <style>
    :root {{
      --bg: #f6f7f9;
      --surface: #ffffff;
      --ink: #141923;
      --muted: #5c6675;
      --line: #e4e8ef;
      --accent: #183b66;
      --accent-soft: #eaf1fb;
      --ok: #156d47;
      --ok-soft: #e6f6ee;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans CJK SC", sans-serif;
      -webkit-font-smoothing: antialiased;
    }}
    .wrap {{
      max-width: 720px;
      margin: 0 auto;
      padding: 20px 16px 56px;
    }}
    header {{
      margin-bottom: 18px;
    }}
    .kicker {{
      font-size: 12px;
      letter-spacing: 1.5px;
      color: var(--accent);
      font-weight: 600;
      margin-bottom: 6px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 24px;
      line-height: 1.25;
      letter-spacing: -0.3px;
    }}
    .stats {{
      font-size: 13px;
      color: var(--muted);
      margin-bottom: 14px;
    }}
    .search {{
      width: 100%;
      padding: 12px 14px;
      font-size: 15px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: var(--surface);
      color: var(--ink);
      outline: none;
    }}
    .search:focus {{
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(24, 59, 102, 0.1);
    }}
    .list {{
      display: grid;
      gap: 12px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 16px;
    }}
    .card-meta {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
    }}
    .issue-no {{
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
    }}
    .badge {{
      font-size: 11px;
      font-weight: 600;
      padding: 3px 8px;
      border-radius: 999px;
    }}
    .badge-live {{
      background: var(--ok-soft);
      color: var(--ok);
    }}
    .badge-ext {{
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .card-title {{
      margin: 0 0 14px;
      font-size: 17px;
      line-height: 1.45;
      font-weight: 600;
    }}
    .card-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 600;
      text-decoration: none;
      transition: opacity 0.15s ease;
    }}
    .btn:active {{ opacity: 0.78; }}
    .btn-primary {{
      background: var(--accent);
      color: #ffffff;
      flex: 1 1 200px;
    }}
    .btn-muted {{
      background: var(--accent-soft);
      color: var(--accent);
      flex: 1 1 200px;
    }}
    .btn-ghost {{
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--line);
    }}
    .empty {{
      display: none;
      text-align: center;
      padding: 32px 16px;
      color: var(--muted);
      font-size: 14px;
    }}
    footer {{
      margin-top: 28px;
      font-size: 12px;
      color: var(--muted);
      text-align: center;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="kicker">AWKN-LAB · 100 AI SHOVELS</div>
      <h1>用 AI 重做 100 个小生意</h1>
      <div class="stats">已收录 {len(issues)} 期 · {online_count} 把铲子支持手机直接点开使用（零安装、数据留本地）</div>
      <input id="q" class="search" type="search" placeholder="搜期数、行业或铲子名（如：简历、回忆录、报价）" autocomplete="off">
    </header>
    <main class="list" id="list">
{cards_block}
    </main>
    <div class="empty" id="empty">没有匹配的期数或铲子</div>
    <footer>开源仓库：github.com/AWKN-Lab/100-ai-shovels</footer>
  </div>
  <script>
    (function () {{
      var input = document.getElementById("q");
      var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
      var empty = document.getElementById("empty");
      input.addEventListener("input", function () {{
        var kw = input.value.trim().toLowerCase();
        var shown = 0;
        cards.forEach(function (c) {{
          var ok = !kw || c.getAttribute("data-search").toLowerCase().indexOf(kw) !== -1;
          c.style.display = ok ? "" : "none";
          if (ok) shown++;
        }});
        empty.style.display = shown === 0 ? "block" : "none";
      }});
      var beaconEndpoint = "";
      document.addEventListener("click", function (e) {{
        var a = e.target.closest("a[data-track]");
        if (!a) return;
        var key = "shovel_click_" + a.getAttribute("data-track");
        try {{
          var n = parseInt(localStorage.getItem(key) || "0", 10) + 1;
          localStorage.setItem(key, String(n));
        }} catch (_) {{}}
        if (beaconEndpoint && navigator.sendBeacon) {{
          navigator.sendBeacon(beaconEndpoint, JSON.stringify({{
            event: a.getAttribute("data-track"),
            ts: Date.now()
          }}));
        }}
      }});
    }})();
  </script>
</body>
</html>
"""


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    issues = collect_issues(repo_root)
    if not issues:
        raise SystemExit("No issues found")
    out_file = repo_root / "index.html"
    out_file.write_text(render_html(issues), encoding="utf-8")
    (repo_root / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Generated {out_file} with {len(issues)} issues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
