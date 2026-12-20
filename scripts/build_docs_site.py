"""Render docs/PROJECT_GUIDE.md into a standalone static HTML page (docs/index.html).

The page is self-contained (inline CSS/JS, no external requests) and references the
diagram SVGs with relative paths (diagrams/*.svg), so it can be served directly by
GitHub Pages from the /docs folder.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "PROJECT_GUIDE.md"
OUT = ROOT / "docs" / "index.html"


def slug(text: str, separator: str = "-") -> str:
    """GitHub-style heading anchor, matching the in-document TOC links."""
    value = text.strip().lower()
    value = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", value)
    return value.replace(" ", separator)


CSS = """
:root{
  --bg:#ffffff; --bg-soft:#f7f9fc; --ink:#0f172a; --muted:#5b6b82; --line:#e6ecf5;
  --blue:#2563eb; --blue-soft:#eaf2fe; --code-bg:#f1f5f9; --radius:14px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:78px}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;
  font-size:15.5px;line-height:1.78;-webkit-font-smoothing:antialiased;
}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}
/* top bar */
.topbar{
  position:sticky;top:0;z-index:50;display:flex;align-items:center;gap:14px;
  padding:12px 26px;background:rgba(255,255,255,.92);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--line);
}
.topbar .brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:17px;letter-spacing:.2px}
.topbar .dot{width:22px;height:22px;border-radius:8px;background:linear-gradient(135deg,#2563eb,#7c3aed);box-shadow:0 4px 10px rgba(37,99,235,.28)}
.topbar .tag{font-size:12px;color:var(--muted);font-weight:500;margin-left:2px}
.topbar .spacer{flex:1}
.topbar .gh{
  font-size:12.5px;color:#334155;border:1px solid var(--line);border-radius:999px;
  padding:5px 12px;background:#fff;
}
/* layout */
.layout{display:grid;grid-template-columns:272px minmax(0,1fr);gap:0;align-items:start}
.sidebar{
  position:sticky;top:69px;height:calc(100vh - 69px);overflow-y:auto;
  background:var(--bg-soft);border-right:1px solid var(--line);padding:18px 14px 40px 20px;
}
.sidebar h4{margin:4px 0 10px;font-size:12px;letter-spacing:.08em;color:var(--muted);text-transform:uppercase}
.sidebar ul{margin:0;padding:0;list-style:none}
.sidebar > div > ul > li > a{display:block;padding:5px 8px;border-radius:8px;font-size:13.5px;color:#1f2937;font-weight:600;margin:2px 0}
.sidebar ul ul{margin:0 0 6px 10px;padding-left:8px;border-left:1px solid var(--line)}
.sidebar ul ul a{display:block;padding:3px 8px;border-radius:8px;font-size:12.5px;color:#5b6b82;font-weight:400;line-height:1.5}
.sidebar a:hover{background:#e9f1fe;text-decoration:none}
.sidebar a.active{background:#e3eefe;color:#1d4ed8}
.content{max-width:1120px;padding:34px 46px 100px;margin:0 auto;min-width:0}
/* typography */
.content h1{font-size:30px;line-height:1.3;margin:6px 0 6px;letter-spacing:-.4px}
.content blockquote{
  margin:16px 0 26px;padding:12px 16px;background:var(--bg-soft);
  border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:12px;color:#475569;font-size:14px;
}
.content blockquote p{margin:4px 0}
.content h2{
  font-size:23px;margin:46px 0 14px;padding-bottom:10px;border-bottom:1px solid var(--line);
  letter-spacing:-.2px;
}
.content h3{font-size:17.5px;margin:30px 0 10px;color:#1e293b}
.content h4{font-size:15px;margin:22px 0 8px;color:#334155}
.content p{margin:10px 0}
.content ul,.content ol{padding-left:24px;margin:10px 0}
.content li{margin:5px 0}
.content li>p{margin:4px 0}
.content hr{border:0;border-top:1px solid var(--line);margin:38px 0}
/* inline code + code blocks */
code{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;
  font-size:.88em;background:var(--code-bg);color:#0f172a;padding:1.5px 6px;border-radius:6px;
  border:1px solid #e2e8f0;
}
pre{
  background:#0f172a;color:#e2e8f0;padding:16px 18px;border-radius:12px;overflow-x:auto;
  border:1px solid #1e293b;margin:14px 0;
}
pre code{background:transparent;border:0;color:inherit;padding:0;font-size:12.8px;line-height:1.65}
/* tables */
table{
  width:100%;border-collapse:separate;border-spacing:0;margin:16px 0;font-size:13.5px;
  border:1px solid var(--line);border-radius:12px;overflow:hidden;
}
thead th{background:var(--bg-soft);text-align:left;font-weight:700;color:#0f172a}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top;line-height:1.62}
tbody tr:nth-child(even) td{background:#fbfcfe}
tbody tr:last-child td{border-bottom:0}
/* images + captions */
.content img{
  display:block;max-width:100%;height:auto;margin:18px auto 6px;
  border:1px solid var(--line);border-radius:14px;background:#fff;
  box-shadow:0 6px 22px rgba(15,23,42,.08);
}
.content p.caption{text-align:center;font-size:12.5px;color:var(--muted);margin:0 0 20px}
/* misc */
.totop{
  position:fixed;right:22px;bottom:22px;z-index:60;width:40px;height:40px;border-radius:12px;
  border:1px solid var(--line);background:#fff;color:#334155;cursor:pointer;font-size:16px;
  box-shadow:0 6px 18px rgba(15,23,42,.12);display:none;
}
.totop.show{display:block}
.totop:hover{background:var(--bg-soft)}
.footnote{color:var(--muted);font-size:12.5px}
@media (max-width:1000px){
  .layout{grid-template-columns:1fr}
  .sidebar{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}
  .content{padding:24px 18px 72px}
}
@media print{
  .topbar,.sidebar,.totop{display:none}
  .layout{display:block}
  .content{max-width:none;padding:0}
  pre{white-space:pre-wrap}
}
"""

JS = """
(function(){
  var bars = document.querySelectorAll('.sidebar a[href^="#"]');
  var map = new Map();
  bars.forEach(function(a){ map.set(decodeURIComponent(a.getAttribute('href')).slice(1), a); });
  var heads = Array.prototype.slice.call(document.querySelectorAll('.content h2[id], .content h3[id]'));
  function mark(id){
    bars.forEach(function(a){ a.classList.remove('active'); });
    var hit = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].id === id) { hit = heads[i]; break; }
    }
    if (!hit) return;
    var link = map.get(hit.id);
    if (link) {
      link.classList.add('active');
      var top = document.querySelector('.sidebar');
      var y = link.offsetTop - top.offsetTop - 90;
      if (y > 0) top.scrollTo({ top: y, behavior: 'smooth' });
    }
  }
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(e){ if (e.isIntersecting) mark(e.target.id); });
  }, { rootMargin: '-70px 0px -76% 0px', threshold: 0 });
  heads.forEach(function(h){ io.observe(h); });
  var btn = document.querySelector('.totop');
  window.addEventListener('scroll', function(){
    btn.classList.toggle('show', window.scrollY > 600);
  });
  btn.addEventListener('click', function(){ window.scrollTo({ top: 0, behavior: 'smooth' }); });
})();
"""


def strip_inline_toc(source: str) -> str:
    """The site has a sticky sidebar TOC, so drop the in-document '## 目录' block."""
    text = source
    marker = "## 目录"
    start = text.find(marker)
    if start == -1:
        return text
    end = text.find("\n---", start)
    if end == -1:
        return text
    return text[:start] + text[end:]


def main() -> int:
    source = DOC.read_text(encoding="utf-8")
    source = strip_inline_toc(source)
    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={
            "toc": {"slugify": slug, "toc_depth": "2-3", "permalink": False},
        },
    )
    body = md.convert(source)
    toc_html = md.toc

    # Turn the caption paragraphs ("<p><em>图：...</em></p>") into styled captions.
    body = re.sub(
        r"<p>\s*<em>(图[：:].*?)</em>\s*</p>",
        lambda m: f'<p class="caption">{m.group(1)}</p>',
        body,
    )
    # Open external links in a new tab.
    body = body.replace('href="https://github.com/', 'target="_blank" rel="noopener" href="https://github.com/')

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ovi-Agent 项目文档 · 长任务自进化桌面 AI Agent Harness</title>
<meta name="description" content="Ovi-Agent：从零实现的长任务本地 AI Agent Harness（Electron + Python Host + JSON-RPC，检查点/恢复、审批、记忆、MCP、Skill RSI）。">
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="brand"><span class="dot"></span>Ovi-Agent<span class="tag">长任务自进化桌面 AI Agent Harness</span></div>
  <div class="spacer"></div>
  <a class="gh" target="_blank" rel="noopener" href="https://github.com/blankbrains/Ovi-Agent">GitHub 仓库</a>
</header>
<div class="layout">
  <aside class="sidebar" aria-label="文档目录">
    <h4>目录</h4>
    {toc_html}
  </aside>
  <main class="content">
{body}
  </main>
</div>
<button class="totop" aria-label="回到顶部" title="回到顶部">↑</button>
<script>{JS}</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes), toc entries: {toc_html.count('<a ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
