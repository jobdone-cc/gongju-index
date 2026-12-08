"""Build the public, read-only GitHub Pages edition."""
from pathlib import Path
import shutil

from app import (
    CATEGORIES, ROOT, SEED, SITE_NAME, STAGES, card, e, external, flag,
    hero_title, market_badge, options, summary_text,
)

OUT = ROOT / "docs"


def layout(title, content, prefix="", search=False):
    script = '<script defer src="filter.js"></script>' if search else ''
    return f"""<!doctype html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}｜{e(SITE_NAME)}</title><link rel="stylesheet" href="{prefix}static/style.css">{script}</head>
<body><header class="nav"><div class="wrap">
<a class="brand" href="{prefix}index.html"><span class="mark" aria-hidden="true">工</span>{e(SITE_NAME)}</a>
<nav class="navlinks" aria-label="主選單"><a href="{prefix}index.html#catalog">探索工具</a>
<a class="button secondary" href="{prefix}contribute.html">作者投稿</a></nav>
</div></header>{content}
<footer class="footer"><div class="wrap"><span class="muted">{e(SITE_NAME)} · 台灣工程軟體目錄</span></div></footer>
</body></html>"""


def home():
    sections = "".join(
        f"<div><span>{e(c)}</span><strong>{sum(p['category'] == c for p in SEED):02d}</strong></div>"
        for c in ("工地影像", "施工日誌", "工程計算", "工程法規")
    )
    items, supplemental_items = [], []
    for p in SEED:
        item = card(p).replace(f'href="/tools/{p["id"]}"', f'href="tools/{p["id"]}.html"')
        description = " ".join([p["developer"], *p["features"]])
        attrs = " ".join(f'data-{k}="{e(v)}"' for k, v in {
            "category": p["category"], "stage": p["stage"], "keywords": description,
        }.items())
        group = supplemental_items if p.get("market") else items
        group.append(item.replace('<a class="card"', f'<a class="card" {attrs}', 1))

    supplemental = f"""
<section id="supplemental" class="catalog-supplement" aria-labelledby="supplemental-title" data-catalog-group>
<div class="list-header"><h2 id="supplemental-title">補充收錄</h2></div>
<p class="muted">補齊已找到的工具。各卡片標示台灣公司、海外開發或台灣關聯待確認。</p>
<div class="cards">{''.join(supplemental_items)}</div></section>""" if supplemental_items else ""

    return layout("探索台灣工程軟體", f"""
<main><section class="hero"><div class="wrap"><div><h1>{hero_title()}</h1>
<p>收齊台灣工程團隊與獨立開發者做的工具，從工地拍照、施工日誌到工程計算、法規速查。</p>
<a class="button" href="#catalog">瀏覽工具</a></div>
<aside class="hero-side" aria-label="分類數量"><small>工具分類</small>{sections}</aside></div></section>
<div class="wrap content" id="catalog"><section class="panel filter" aria-label="搜尋與篩選">
<form id="filters" action="#catalog">
<label class="field"><span>搜尋</span><input name="q" type="search" placeholder="例如：GPS、日報、派工"></label>
<label class="field"><span>用途</span><select name="category">{options(CATEGORIES, prompt="全部用途")}</select></label>
<label class="field"><span>產品狀態</span><select name="stage">{options(STAGES, prompt="全部狀態")}</select></label>
<button class="button" type="submit">搜尋</button></form></section>
<div class="list-header"><h2>工程軟體目錄</h2><span class="muted" id="count" role="status">{len(SEED)} 項工具</span></div>
<p class="notice" id="empty" hidden>沒有符合的工具。<button class="button secondary" id="reset-filters">清除篩選</button></p>
<div class="cards" data-catalog-group>{''.join(items)}</div>{supplemental}</div></main>""", search=True)


def detail(p):
    features = "".join(f"<li>{e(f)}</li>" for f in p["features"])
    sources = "".join(f'<li><a href="{e(url)}" rel="noopener noreferrer">{e(label)}</a></li>'
                      for label, url in p["sources"] if external(url))
    heading = "貼文自述" if p["stage"] == "社群線索" else "編輯整理"
    verification = p["verification"].replace("使用者提供的", "")
    return layout(p["name"], f"""<main class="wrap content narrow detail">
<div class="detail-top"><p><a href="../index.html#catalog">工具目錄</a> / {e(p['category'])}</p>
{flag(p['stage'])}{market_badge(p)}<h1>{e(p['name'])}</h1><p class="muted">{e(p['developer'])}</p></div>
<section class="panel"><h2>{heading}</h2><p>{e(summary_text(p))}</p>
{"<p>" + e(p["description"]) + "</p>" if p["description"] else ""}
{"<ul>" + features + "</ul>" if features else ""}
{"<p class='muted'>查核備註｜" + e(verification) + "</p>" if verification else ""}
{"<h3>公開來源</h3><ul>" + sources + "</ul>" if sources else ""}</section></main>""", prefix="../")


def main():
    (OUT / "tools").mkdir(parents=True, exist_ok=True)
    (OUT / "static").mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "static/style.css", OUT / "static/style.css")
    shutil.copyfile(ROOT / "static/filter.js", OUT / "filter.js")
    (OUT / ".nojekyll").touch()
    (OUT / "index.html").write_text(home(), encoding="utf-8")
    (OUT / "contribute.html").write_text(layout("作者投稿", """
<main class="wrap content narrow"><section class="panel"><h1>作者投稿</h1>
<p>開放後可匿名提供新工具，或補充已收錄產品的特色、優勢與使用情境。投稿會由編輯先審閱。</p>
<p class="notice">線上投稿尚未開放。</p><a href="index.html#catalog">返回工具目錄</a>
</section></main>"""), encoding="utf-8")
    for product in SEED:
        (OUT / "tools" / (product["id"] + ".html")).write_text(detail(product), encoding="utf-8")
    print(f"Built {len(SEED)} product pages in {OUT}")


if __name__ == "__main__":
    main()
