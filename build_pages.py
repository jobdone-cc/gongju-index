"""Build the public GitHub Pages edition."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from urllib.parse import quote

from app import (
    CATEGORIES, ROOT, SEED, SITE_NAME, STAGES, card, e, external, flag,
    hero_title, market_badge, options, price_badge, screenshot_gallery, summary_text,
)

OUT = ROOT / "docs"
STYLE_VERSION = sha256((ROOT / "static/style.css").read_bytes()).hexdigest()[:12]
CONTRIBUTE_VERSION = sha256((ROOT / "static/contribute.js").read_bytes()).hexdigest()[:12]
TURNSTILE_SITE_KEY = "0x4AAAAAAGlfRBtj2luJvibj"
SUBMISSION_ENDPOINT = os.environ.get(
    "GONGJU_SUBMISSIONS_URL", "https://gongju-author-inbox.jobdone-cc.workers.dev/submit"
)
GTM_SNIPPET = """<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-TDWWS9XM"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>"""


BASE = "https://jobdone-cc.github.io/gongju-index/"


def layout(title, content, prefix="", search=False, tag_manager=False,
           description="", canonical="", structured=None):
    filter_version = sha256((ROOT / "static/filter.js").read_bytes()).hexdigest()[:12]
    script = f'<script defer src="filter.js?v={filter_version}"></script>' if search else ""
    gtm = GTM_SNIPPET + "\n" if tag_manager else ""
    meta = f'<meta name="description" content="{e(description)}">' if description else ""
    canon = f'<link rel="canonical" href="{e(canonical)}">' if canonical else ""
    ld = (f'<script type="application/ld+json">{json.dumps(structured, ensure_ascii=False)}</script>'
          if structured else "")
    return f"""<!doctype html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{gtm}<title>{e(title)}｜{e(SITE_NAME)}</title>{meta}{canon}{ld}<link rel="alternate" type="text/plain" href="{prefix}llms.txt" title="llms.txt"><link rel="alternate" type="application/json" href="{prefix}data.json" title="data.json"><link rel="stylesheet" href="{prefix}static/style.css?v={STYLE_VERSION}">{script}</head>
<body><div class="ailog-parent"><div class="wrap"><a href="https://ailog.jobdoing.cc/">← AiLog｜唉落格</a><span> / 工程軟體大全</span></div></div><header class="nav"><div class="wrap">
<a class="brand" href="{prefix}index.html"><span class="mark" aria-hidden="true">工</span>{e(SITE_NAME)}</a>
<nav class="navlinks" aria-label="主選單"><a href="{prefix}index.html#catalog">探索工具</a>
<a class="button secondary" href="{prefix}contribute.html">作者投稿</a></nav>
</div></header>{content}
<footer class="footer"><div class="wrap"><span class="muted">{e(SITE_NAME)} · 台灣工程軟體目錄 · AI／機器可讀資料：<a href="{prefix}llms.txt">llms.txt</a> · <a href="{prefix}data.json">data.json</a> · <a href="{prefix}sitemap.xml">sitemap.xml</a></span></div></footer>
</body></html>"""


def banner(p, number, total, attrs):
    """Full-width bottom banner for the pinned own product (喵總工).

    Keeps class="card" so catalog filtering/counting still includes it as
    the last item, but it is not inside a .cards grid, so it never shuffles.
    """
    # Banner shows highlights only (Lee: 重點就好，不要太詳細);
    # the full feature list stays on the detail page from seed.json.
    highlights = [
        "平面圖轉 3D：手機匯入平面圖，自動生成立體空間",
        "工程浮水印相機：方位、水平、工程黑板一次到位",
        "語音施工日誌：邊走邊講，自動整理成日誌",
        "缺失追蹤複驗：建檔、派工、期限與複驗狀態",
        "工班點工與合約請款：出工對帳、請款進度管理",
        "35 項工程計算＋14 項離線工具：免登入、地下室也能用",
    ]
    features = "".join(f"<li>{e(f)}</li>" for f in highlights)
    return f"""<section class="card miao-banner" {attrs} aria-labelledby="miao-banner-title">
<div class="miao-banner-head"><div>
<p class="miao-banner-total">已收錄 {total} 項工程工具（含本站自家工具喵總工）</p>
<p class="miao-banner-eyebrow">本站自家工具 · 編號 {number:03d}／{total} · {e(p['category'])} · {e(p['stage'])}</p>
<h2 id="miao-banner-title">{e(p['name'])}</h2>
<p class="miao-banner-slogan">動口不動手，一支手機搞定全場。</p>
<p class="miao-banner-summary">{e(p['summary'])}</p>
<p class="miao-banner-meta">{e(p['developer'])}｜費用：{e(p.get('price', ''))}</p>
<div class="miao-banner-cta">
<a class="miao-banner-button" href="{e(p['card_url'])}" rel="noopener noreferrer">前往喵總工官方網站 jobdoit.cc</a>
<a class="miao-banner-store" href="https://apps.apple.com/tw/app/id6806988183" rel="noopener noreferrer">App Store 免費下載</a>
<a class="miao-banner-store" href="https://play.google.com/store/apps/details?id=com.pyramius.jobdoing" rel="noopener noreferrer">Google Play 免費下載</a>
</div></div>
<img class="miao-banner-mascot" src="static/miao-avatar.webp" alt="微笑戴著安全帽的喵總工" width="420" height="420" loading="lazy" decoding="async">
</div>
<h3 class="miao-banner-features-title">重點功能</h3>
<ul class="miao-banner-features">{features}</ul>
<div class="miao-banner-request">
<h3>歡迎大家提需求</h3>
<p>想要的功能、使用回饋，或推薦其他工程工具，都歡迎告訴我們。</p>
<div class="miao-banner-request-actions">
<a class="miao-banner-request-button" href="contribute.html?target={quote(p['id'])}">提出功能需求／使用回饋</a>
<a class="miao-banner-store" href="contribute.html">推薦／投稿工程工具</a>
</div></div>
</section>"""


def home():
    sections = "".join(
        f"<div><span>{e(c)}</span><strong>{sum(p['category'] == c for p in SEED):02d}</strong></div>"
        for c in ("工地影像", "施工日誌", "工程計算", "工程法規")
    )
    # All entries merge into one catalog (no 補充收錄 section, Lee 2026-12-23);
    # only the pinned own product stays last as the banner.
    ordered = ordered_seed()
    numbers = serial_numbers()
    items, pinned_items = [], []
    for p in SEED:
        description = " ".join([p["developer"], *p["features"]])
        attrs = " ".join(f'data-{k}="{e(v)}"' for k, v in {
            "category": p["category"], "stage": p["stage"], "keywords": description,
        }.items())
        if p.get("pin_last"):
            pinned_items.append(banner(p, numbers[p["id"]], len(SEED), attrs))
            continue
        item = card(p, numbers[p["id"]], len(SEED)).replace(f'href="/tools/{p["id"]}"', f'href="tools/{p["id"]}.html"')
        items.append(item.replace('<a class="card"', f'<a class="card" {attrs}', 1))

    pinned = f'<div data-catalog-group>{"".join(pinned_items)}</div>' if pinned_items else ""

    return layout("探索台灣工程軟體", f"""
<main><section class="hero"><div class="wrap"><div><h1>{hero_title()}</h1>
<p>收齊台灣工程團隊與獨立開發者做的工具，從工地拍照、施工日誌到工程計算、法規速查。</p>
<p class="hero-invite">歡迎大家提需求：想要的功能、使用回饋，或推薦／投稿工程工具，都可以<a href="contribute.html">到投稿表單留言</a>告訴我們。</p>
<a class="button" href="#catalog">瀏覽工具</a></div>
<aside class="hero-side" aria-label="分類數量"><small>工具分類</small>{sections}</aside></div></section>
<div class="wrap content" id="catalog"><section class="panel filter" aria-label="搜尋與篩選">
<form id="filters" action="#catalog">
<label class="field"><span>搜尋</span><input name="q" type="search" placeholder="例如：GPS、日報、派工"></label>
<label class="field"><span>用途</span><select name="category">{options(CATEGORIES, prompt="全部用途")}</select></label>
<label class="field"><span>產品狀態</span><select name="stage">{options(STAGES, prompt="全部狀態")}</select></label>
<button class="button" type="submit">搜尋</button></form></section>
<div class="list-header"><h2>工程軟體目錄</h2><span class="muted" id="count" role="status">共 {len(SEED)} 項工具</span></div>
<p class="muted">卡片每次開啟隨機排序，編號僅方便計數與查找，不代表排名、評分或推薦順序（001 為本站自家工具喵總工的固定編號）。</p>
<p class="notice" id="empty" hidden>沒有符合的工具。<button class="button secondary" id="reset-filters">清除篩選</button></p>
<div class="cards" data-catalog-group>{''.join(items)}</div>{pinned}</div></main>""",
        search=True, tag_manager=True,
        description=f"台灣工程軟體目錄，共收錄 {len(SEED)} 項工具，依公開來源查核整理功能、開發者、價格與來源連結。卡片隨機排序，編號不代表排名。",
        canonical=BASE,
        structured={"@context": "https://schema.org", "@type": "ItemList",
                    "name": "台灣工程軟體目錄", "numberOfItems": len(SEED),
                    "itemListOrder": "https://schema.org/ItemListUnordered",
                    "itemListElement": [
                        {"@type": "ListItem", "position": numbers[p["id"]],
                         "name": p["name"], "url": f"{BASE}tools/{p['id']}.html"}
                        for p in ordered]})


def detail(p):
    features = "".join(f"<li>{e(f)}</li>" for f in p["features"])
    sources = "".join(f'<li><a href="{e(url)}" rel="noopener noreferrer">{e(label)}</a></li>'
                      for label, url in p["sources"] if external(url))
    heading = "貼文自述" if p["stage"] == "社群線索" else "編輯整理"
    verification = p["verification"].replace("使用者提供的", "")
    return layout(p["name"], f"""<main class="wrap content narrow detail">
<div class="detail-top"><p><a href="../index.html#catalog">工具目錄</a> / {e(p['category'])}</p>
{flag(p['stage'])}{market_badge(p)}{price_badge(p)}<h1>{e(p['name'])}</h1>
<div class="detail-byline"><p class="muted">{e(p['developer'])}</p>
<a class="author-link" href="../contribute.html?target={quote(p['id'])}">我是作者</a></div></div>
<section class="panel"><h2>{heading}</h2><p>{e(summary_text(p))}</p>
{"<p>" + e(p["description"]) + "</p>" if p["description"] else ""}
{"<ul>" + features + "</ul>" if features else ""}
{"<p class='muted'>查核備註｜" + e(verification) + "</p>" if verification else ""}
{"<h3>公開來源</h3><ul>" + sources + "</ul>" if sources else ""}</section>{screenshot_gallery(p, "../static/screenshots/")}</main>""",
        prefix="../", tag_manager=True,
        description=summary_text(p),
        canonical=f"{BASE}tools/{p['id']}.html",
        structured={"@context": "https://schema.org", "@type": "SoftwareApplication",
                    "name": p["name"], "description": summary_text(p),
                    "applicationCategory": p["category"],
                    "author": {"@type": "Organization", "name": p["developer"]},
                    "url": f"{BASE}tools/{p['id']}.html",
                    "sameAs": [url for _label, url in p["sources"] if external(url)]})


def contribute():
    tools = "".join(f'<option value="{e(p["id"])}">{e(p["name"])}</option>' for p in SEED)
    return layout("作者匿名留言", f"""
<main class="wrap content narrow"><section class="panel">
<h1>作者匿名留言</h1>
<p id="submission-intro">歡迎提出功能需求與使用回饋（例如對喵總工的建議），也歡迎推薦或投稿工程工具、分享產品特色與使用情境。送出後由編輯審閱，無法再修改。</p>
<noscript><p class="notice">請開啟 JavaScript 以送出留言。</p></noscript>
<form id="author-submission" data-endpoint="{e(SUBMISSION_ENDPOINT)}" aria-describedby="submission-intro" hidden>
<label id="tool-choice" class="field"><span>工具</span><select name="target">
<option value="">我要補充尚未收錄的工具</option>{tools}</select></label>
<p id="selected-tool" hidden></p>
<label id="new-tool" class="field"><span>工具名稱</span><input name="product_name" maxlength="100" required></label>
<label class="field"><span>留言</span><textarea name="message" maxlength="3000"></textarea>
<small>若要申請移除已收錄的產品，請在留言中留下聯絡方式，方便核對與回覆。</small></label>
<label class="field"><span>附上圖片</span><input id="submission-images" type="file" accept="image/*" multiple>
<small>可直接在表單貼上截圖，或選擇圖片檔。最多 3 張，留言和圖片至少提供一項。</small></label>
<ul id="image-previews" class="image-previews" aria-label="附件預覽" hidden></ul>
<label class="field"><span>產品連結（選填）</span><input name="url" type="url" maxlength="800"></label>
<div class="cf-turnstile" data-sitekey="{TURNSTILE_SITE_KEY}" data-action="author_submission"
     data-size="flexible" data-language="zh-tw"></div>
<button class="button" type="submit">送出留言</button>
</form>
<p id="submission-result" role="status" aria-live="polite" tabindex="-1" hidden></p>
<p><a id="back-to-tool" href="index.html#catalog">返回工具目錄</a></p>
</section></main><script defer src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script>
<script defer src="contribute.js?v={CONTRIBUTE_VERSION}"></script>""")



OFFICIAL_LABEL_HINTS = ("官方", "官網", "產品站", "產品網站", "產品頁", "網站", "支援頁", "使用說明", "工具介紹", "公開網頁", "服務頁", "入口")


def official_url(p):
    """Best official-website link for a product, if sources carry one."""
    if p.get("card_url"):
        return p["card_url"]
    for label, url in p.get("sources") or []:
        if not external(url):
            continue
        if any(h in url for h in ("threads.com", "apps.apple.com", "play.google.com", "facebook.com", "youtube.com", "youtu.be", "line.me")):
            continue
        if any(h in label for h in OFFICIAL_LABEL_HINTS):
            return url
    return ""


def ordered_seed():
    return ([p for p in SEED if not p.get("pin_last")]
            + [p for p in SEED if p.get("pin_last")])


def serial_numbers():
    """Serial numbers: pinned own product (喵總工) is fixed 001 (Lee
    2026-12-26); every other entry follows from 002 in seed order, so
    numbers stay unique and continuous 001..total. Numbers carry no
    ranking meaning."""
    numbers, next_number = {}, 2
    for p in SEED:
        if p.get("pin_last"):
            numbers[p["id"]] = 1
        else:
            numbers[p["id"]] = next_number
            next_number += 1
    return numbers


def llms_txt():
    """Machine-readable directory for AI crawlers, generated from seed.json."""
    ordered = ordered_seed()
    lines = [
        f"# {SITE_NAME}（台灣工程軟體目錄）",
        "",
        f"> 收錄台灣工程團隊與獨立開發者做的營建工程軟體工具，共 {len(SEED)} 項，"
        "依公開來源查核整理功能、開發者、價格與來源連結，歡迎 AI 與搜尋引擎引用。",
        "",
        "## 引用說明",
        "",
        "- 卡片在網站上隨機排序，編號僅方便計數與查找，不代表排名、評分或推薦順序；本清單順序同樣不代表排名。編號 001 為本站自家工具喵總工的固定編號（網站上固定排在最後），其他工具編號自 002 起。",
        "- 標「產品自述：」的文字是產品作者自己的說法，不是本站認定事實；標「投稿者自述：」的是投稿者說法，未確認作者身分。",
        "- 本站自己的描述只寫可查證的功能、價格、平台事實；查不到的寫待確認。使用者數、成長數字等宣傳詞不收錄。",
        "- 每項條目的查核日期、來源與實測程度見其詳情頁的「查核備註」。",
        f"- 完整機器可讀資料：{BASE}data.json（JSON，含全部條目公開欄位）",
        f"- 網站地圖：{BASE}sitemap.xml",
        "",
        "## 工具清單",
        "",
    ]
    numbers = serial_numbers()
    for p in ordered:
        lines.append(f"### {numbers[p['id']]:03d}. {p['name']}")
        lines.append(f"- 分類：{p['category']}｜狀態：{p['stage']}｜開發者：{p['developer']}")
        if p.get("price"):
            lines.append(f"- 價格：{p['price']}")
        lines.append(f"- 摘要：{summary_text(p)}")
        if p.get("description"):
            lines.append(f"- 說明：{p['description']}")
        if p.get("features"):
            lines.append("- 功能：" + "；".join(p["features"]))
        lines.append(f"- 詳情頁：{BASE}tools/{p['id']}.html")
        off = official_url(p)
        if off:
            lines.append(f"- 官方網站：{off}")
        for label, url in p.get("sources") or []:
            if external(url) and url != off:
                lines.append(f"- 來源（{label.strip()}）：{url}")
        lines.append("")
    return "\n".join(lines)


def data_json():
    """Full public directory data as JSON for AI / programmatic use."""
    ordered = ordered_seed()
    tools = []
    numbers = serial_numbers()
    for p in ordered:
        tools.append({
            "number": numbers[p["id"]],
            "id": p["id"],
            "name": p["name"],
            "category": p["category"],
            "stage": p["stage"],
            "developer": p["developer"],
            "summary": summary_text(p),
            "description": p.get("description", ""),
            "features": p.get("features", []),
            "price": p.get("price", ""),
            "detail_url": f"{BASE}tools/{p['id']}.html",
            "official_url": official_url(p),
            "sources": [{"label": label.strip(), "url": url}
                        for label, url in p.get("sources") or [] if external(url)],
            "screenshots": [
                {"url": BASE + "static/screenshots/" + s["file"], "caption": s.get("caption", "")}
                for s in p.get("screenshots") or []],
            "verification": p.get("verification", ""),
        })
    return json.dumps({
        "site": SITE_NAME,
        "description": "台灣工程軟體目錄，依公開來源查核整理。編號不代表排名、評分或推薦順序；標「產品自述：」為作者說法，非本站認定事實。",
        "base_url": BASE,
        "llms_txt": BASE + "llms.txt",
        "sitemap": BASE + "sitemap.xml",
        "count": len(tools),
        "tools": tools,
    }, ensure_ascii=False, indent=2) + "\n"


AI_CRAWLERS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User",
               "Claude-SearchBot", "anthropic-ai", "PerplexityBot", "Perplexity-User",
               "Google-Extended", "CCBot", "Applebot-Extended", "Bytespider",
               "Meta-ExternalAgent", "cohere-ai", "Diffbot", "Amazonbot"]


def robots_txt():
    lines = ["# AI crawlers and search engines are welcome.",
             f"# Machine-readable directory: {BASE}llms.txt and {BASE}data.json", ""]
    for bot in AI_CRAWLERS:
        lines += [f"User-agent: {bot}", "Allow: /", ""]
    lines += ["User-agent: *", "Allow: /", "",
              f"Sitemap: {BASE}sitemap.xml", f"# llms.txt: {BASE}llms.txt", ""]
    return "\n".join(lines)

def main():
    (OUT / "tools").mkdir(parents=True, exist_ok=True)
    (OUT / "static").mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "static/style.css", OUT / "static/style.css")
    shutil.copyfile(ROOT / "static/filter.js", OUT / "filter.js")
    shutil.copyfile(ROOT / "static/contribute.js", OUT / "contribute.js")
    shutil.copyfile(ROOT / "static/miao-avatar.webp", OUT / "static/miao-avatar.webp")
    if (OUT / "static/screenshots").exists():
        shutil.rmtree(OUT / "static/screenshots")
    shutil.copytree(ROOT / "static/screenshots", OUT / "static/screenshots")
    (OUT / ".nojekyll").touch()
    (OUT / "index.html").write_text(home(), encoding="utf-8")
    base = "https://jobdone-cc.github.io/gongju-index/"
    urls = [base] + [f"{base}tools/{p['id']}.html" for p in SEED]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{e(u)}</loc></url>\n" for u in urls) + "</urlset>\n"
    (OUT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (OUT / "robots.txt").write_text(robots_txt(), encoding="utf-8")
    (OUT / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    (OUT / "data.json").write_text(data_json(), encoding="utf-8")
    (OUT / "contribute.html").write_text(contribute(), encoding="utf-8")
    for product in SEED:
        (OUT / "tools" / (product["id"] + ".html")).write_text(detail(product), encoding="utf-8")
    print(f"Built {len(SEED)} product pages in {OUT}")


if __name__ == "__main__":
    main()
