"""Local starter for the engineering software directory."""
import argparse
import hmac
import html
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

ROOT = Path(__file__).resolve().parent
SEED = json.loads((ROOT / "seed.json").read_text())
SITE_NAME = "土木建築工程工具大全"
HERO_TITLE = ("見證大工具開發時代", "營造APP維基百科")
CATEGORIES = ("工地影像", "施工日誌", "案場管理", "工班派工", "估價算料", "巡檢驗收", "工程計算", "工程法規", "投標與預算")
STAGES = ("正式產品", "測試中", "網頁預覽", "社群線索")
FIELDS = {
    "name": ("產品名稱", 100),
    "summary": ("一句話介紹", 170),
    "advantages": ("產品特色與優勢", 2400),
    "description": ("功能與使用情境", 3000),
    "url": ("官網／商店／公開示範連結", 800),
}
MAX_POST = 25_000
COOKIE = "gongju_review"
SESSION_AGE = 8 * 3600


def e(value):
    return html.escape(str(value), quote=True)


def external(url):
    try:
        parsed = urlsplit(url)
        return bool(parsed.scheme in {"http", "https"} and parsed.hostname
                    and not parsed.username and not parsed.password
                    and not re.search(r"[\s\\\x00-\x1f\x7f]", url))
    except ValueError:
        return False


def options(values, selected="", prompt=""):
    return (f'<option value="">{e(prompt)}</option>' if prompt else "") + "".join(
        f'<option value="{e(value)}"{" selected" if value == selected else ""}>{e(value)}</option>'
        for value in values
    )


def page(title, content):
    return f"""<!doctype html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}｜{e(SITE_NAME)}</title><link rel="stylesheet" href="/static/style.css"></head>
<body><div class="ailog-parent"><div class="wrap"><a href="https://ailog.jobdoing.cc/">← AiLog｜唉落格</a><span> / 工程軟體大全</span></div></div><header class="nav"><div class="wrap">
<a class="brand" href="/"><span class="mark" aria-hidden="true">工</span>{e(SITE_NAME)}</a>
<nav class="navlinks" aria-label="主選單"><a href="/#catalog">探索工具</a><a class="button" href="/submit">匿名投稿</a></nav>
</div></header>{content}
<footer class="footer"><div class="wrap"><span class="muted">{e(SITE_NAME)} · 台灣工程軟體目錄</span><a href="/review">審稿入口</a></div></footer>
</body></html>"""


def flag(stage):
    return f'<span class="tag{" early" if stage != "正式產品" else ""}">{e(stage)}</span>'


def market_badge(product):
    market = product.get("market")
    if not market:
        return ""
    return f'<span class="tag{" early" if market != "台灣公司" else ""}">{e(market)}</span>'


def price_badge(product):
    price = product.get("price")
    return f'<span class="tag">費用：{e(price)}</span>' if price else ""


def hero_title():
    return "<br>".join(map(e, HERO_TITLE))


def summary_text(product):
    prefix = "文章稱：" if product["stage"] == "社群線索" else ""
    return prefix + product["summary"]


def card(p, number=None, total=None):
    href = p["card_url"] if external(p.get("card_url", "")) else f"/tools/{quote(p['id'])}"
    serial = f'<span class="serial">編號 {number:03d}／{total}</span>' if number else ""
    return f"""<a class="card" href="{e(href)}">
<div class="card-top"><h3>{e(p['name'])}</h3></div><p>{e(summary_text(p))}</p>
<div class="card-footer">{serial}<span>{e(p['category'])}</span>{flag(p['stage'])}{market_badge(p)}{price_badge(p)}
{"<span>作者補充</span>" if p.get("author") else ""}</div></a>"""


def screenshot_gallery(product, prefix):
    screenshots = product.get("screenshots", [])
    if not screenshots:
        return ""
    figures = []
    for screenshot in screenshots:
        filename = screenshot["file"]
        if not re.fullmatch(r"[a-z0-9-]+\.(png|webp)", filename):
            raise ValueError(f"Invalid screenshot filename: {filename}")
        width, height = screenshot.get("width", 720), screenshot.get("height", 1600)
        if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
            raise ValueError("Invalid screenshot dimensions")
        caption = e(screenshot["caption"])
        src = e(prefix + quote(filename))
        figures.append(f'<figure><a href="{src}"><img src="{src}" alt="{caption}" width="{width}" height="{height}" loading="lazy" decoding="async"></a><figcaption>{caption}</figcaption></figure>')
    return f'<section class="panel screenshot-gallery"><h2>實測截圖</h2><div class="screenshot-grid">{"".join(figures)}</div></section>'


class Directory(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, database, password):
        self.database = database
        self.password = password
        with closing(self.connect()) as db, db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS submissions (
                    id INTEGER PRIMARY KEY,
                    payload TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'pending',
                    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires INTEGER NOT NULL
                );
            """)
        super().__init__(address, Handler)

    def connect(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        return db

    def products(self):
        catalog = {p["id"]: dict(p) for p in SEED}
        with closing(self.connect()) as db:
            rows = db.execute(
                "SELECT id, payload FROM submissions WHERE state='approved' ORDER BY id"
            ).fetchall()
        for row in rows:
            sub = json.loads(row["payload"])
            target = sub["target"] or f"author-{row['id']}"
            if target not in catalog:
                catalog[target] = dict(
                    id=target, name=sub["name"], category=sub["category"], stage=sub["stage"],
                    summary=sub["summary"], developer="", description="", features=[],
                    verification="", sources=[],
                )
            catalog[target]["author"] = sub
        return catalog


class Handler(BaseHTTPRequestHandler):
    def send(self, body, status=HTTPStatus.OK, mime="text/html; charset=utf-8", headers=()):
        payload = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Cache-Control", "no-store")
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def render(self, title, body, status=HTTPStatus.OK):
        self.send(page(title, body), status)

    def redirect(self, url, cookie=None):
        headers = [("Location", url)]
        if cookie is not None:
            headers.append(("Set-Cookie", cookie))
        self.send("", HTTPStatus.SEE_OTHER, headers=headers)

    def cookie(self, token, age):
        return f"{COOKIE}={token}; Path=/review; HttpOnly; SameSite=Strict; Max-Age={age}"

    def session(self):
        match = re.search(rf"(?:^|;\s*){COOKIE}=([\w-]+)(?:;|$)", self.headers.get("Cookie", ""))
        if match:
            with closing(self.server.connect()) as db:
                return db.execute("SELECT * FROM sessions WHERE token=? AND expires>?",
                                  (match[1], int(time.time()))).fetchone()
        return None

    def error(self, status, message):
        self.render("頁面訊息", f'<main class="wrap content narrow"><div class="notice error">{e(message)}</div>'
                               '<a href="/">返回工具目錄</a></main>', status)

    def do_GET(self):
        path = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(path.query).items()}
        if path.path == "/":
            self.home(query)
        elif path.path == "/submit":
            self.form({"target": query.get("target", "")})
        elif path.path == "/submit/received":
            self.render("投稿已收到", '<main class="wrap content narrow"><section class="panel"><h1>投稿已收到</h1>'
                        '<p>你的資料已進入待審清單。審核通過後，內容會標記為「作者補充」。</p>'
                        '<a href="/">返回工具目錄</a></section></main>')
        elif path.path == "/review":
            self.review()
        elif path.path == "/static/style.css":
            self.send((ROOT / "static/style.css").read_bytes(), mime="text/css; charset=utf-8")
        elif match := re.fullmatch(r"/static/screenshots/([a-z0-9-]+\.(?:png|webp))", path.path):
            image = ROOT / "static" / "screenshots" / match[1]
            if image.is_file():
                self.send(image.read_bytes(), mime="image/webp" if image.suffix == ".webp" else "image/png")
            else:
                self.error(404, "找不到這張截圖。")
        elif re.fullmatch(r"/tools/[a-z0-9-]+", path.path):
            product = self.server.products().get(path.path.split("/")[-1])
            if product:
                self.detail(product)
            else:
                self.error(404, "找不到這項工具。")
        else:
            self.error(404, "找不到這個頁面。")

    def home(self, query):
        q, cat, stage = (query.get(k, "").strip() for k in ("q", "category", "stage"))
        catalog = list(self.server.products().values())
        results = [
            p for p in catalog if (not cat or p["category"] == cat) and (not stage or p["stage"] == stage)
            and q.casefold() in " ".join((p["name"], p["summary"], p["developer"], p["category"],
                                         p.get("author", {}).get("advantages", ""), *p["features"])).casefold()
        ]
        sections = "".join(
            f"<div><span>{e(c)}</span><strong>{sum(p['category'] == c for p in catalog):02d}</strong></div>"
            for c in ("工地影像", "施工日誌", "工程計算", "工程法規")
        )
        cards = "".join(map(card, results))
        if not cards:
            cards = '<p class="notice">沒有符合的工具。<a href="/#catalog">清除篩選</a></p>'
        self.render("探索台灣工程軟體", f"""
<main><section class="hero"><div class="wrap"><div><h1>{hero_title()}</h1>
<p>收齊台灣工程團隊與獨立開發者做的工具，從工地拍照、施工日誌到工程計算、法規速查。</p>
<a class="button" href="#catalog">瀏覽工具</a></div>
<aside class="hero-side" aria-label="分類數量"><small>工具分類</small>{sections}</aside></div></section>
<div class="wrap content" id="catalog"><section class="panel filter" aria-label="搜尋與篩選">
<form method="get" action="/#catalog">
<label class="field"><span>搜尋</span><input name="q" type="search" value="{e(q)}" placeholder="例如：GPS、日報、派工"></label>
<label class="field"><span>用途</span><select name="category">{options(CATEGORIES, cat, "全部用途")}</select></label>
<label class="field"><span>產品狀態</span><select name="stage">{options(STAGES, stage, "全部狀態")}</select></label>
<button class="button" type="submit">搜尋</button></form></section>
<div class="list-header"><h2>工程軟體目錄</h2><span class="muted">{len(results)} 項工具</span></div>
<div class="cards">{cards}</div></div></main>""")

    def detail(self, p):
        entries = "".join(f"<li>{e(f)}</li>" for f in p["features"])
        links = "".join(f'<li><a href="{e(url)}" rel="noopener noreferrer">{e(label)}</a></li>'
                        for label, url in p["sources"] if external(url))
        editorial = ""
        if p["sources"]:
            heading = "貼文自述" if p["stage"] == "社群線索" else "編輯整理"
            editorial = f'<section class="panel"><h2>{heading}</h2><p>{e(summary_text(p))}</p>'
            if p["description"]:
                editorial += f'<p>{e(p["description"])}</p>'
            if entries:
                editorial += f"<ul>{entries}</ul>"
            if p["verification"]:
                editorial += f'<p class="muted">查核備註｜{e(p["verification"])}</p>'
            if links:
                editorial += f"<h3>公開來源</h3><ul>{links}</ul>"
            editorial += "</section>"
        author = ""
        if a := p.get("author"):
            link = f'<p><a href="{e(a["url"])}" rel="noopener noreferrer">作者提供的產品連結</a></p>' if a["url"] else ""
            author = f"""<section class="panel"><h2>作者補充</h2><p>{e(a['summary'])}</p>
<h3>特色與優勢</h3><p class="pre">{e(a['advantages'])}</p>
<h3>功能與使用情境</h3><p class="pre">{e(a['description'])}</p>{link}</section>"""
        self.render(p["name"], f"""<main class="wrap content narrow detail">
<div class="detail-top"><p><a href="/#catalog">工具目錄</a> / {e(p['category'])}</p>
{flag(p['stage'])}{market_badge(p)}{price_badge(p)}<h1>{e(p['name'])}</h1>
<div class="detail-byline"><p class="muted">{e(p['developer'])}</p>
<a class="author-link" href="/submit?target={quote(p['id'])}">我是作者</a></div></div>
{editorial}{author}{screenshot_gallery(p, "/static/screenshots/")}</main>""")

    def form(self, values, message="", status=HTTPStatus.OK):
        products = self.server.products()
        target = values.get("target", "")
        target_options = '<option value="">新增一款工具</option>' + "".join(
            f'<option value="{e(p["id"])}"{" selected" if p["id"] == target else ""}>{e(p["name"])}</option>'
            for p in products.values()
        )
        name = values.get("name", "") or products.get(target, {}).get("name", "")
        values = {**values, "name": name}
        controls = []
        for key, (label, limit) in FIELDS.items():
            val = e(values.get(key, ""))
            if key in {"advantages", "description"}:
                control = f'<textarea name="{key}" maxlength="{limit}" required>{val}</textarea>'
            else:
                kind = "url" if key == "url" else "text"
                required = "" if key == "url" else " required"
                control = f'<input name="{key}" type="{kind}" value="{val}" maxlength="{limit}"{required}>'
            controls.append(f'<label class="field"><span>{label}{"（選填）" if key == "url" else ""}</span>{control}</label>')
        feedback = f'<p class="notice error" role="alert">{e(message)}</p>' if message else ""
        self.render("匿名投稿", f"""<main class="wrap content narrow">
<h1>匿名投稿</h1><p class="intro">新增工程工具，或補充已收錄產品。無需帳號、姓名或電子郵件。審核通過後會以「作者補充」公開。</p>
{feedback}<form class="panel" method="post" action="/submit">
<label class="field"><span>投稿項目</span><select name="target">{target_options}</select></label>
<label class="field"><span>用途分類</span><select name="category" required>{options(CATEGORIES, values.get("category") or products.get(target, {}).get("category"), "請選用途")}</select></label>
<label class="field"><span>產品狀態</span><select name="stage" required>{options(STAGES, values.get("stage") or products.get(target, {}).get("stage"), "請選狀態")}</select></label>
{''.join(controls)}
<button class="button">送出審核</button></form></main>""", status)

    def review(self, message=""):
        session = self.session()
        if not session:
            warning = f'<p class="notice error" role="alert">{e(message)}</p>' if message else ""
            self.render("審稿登入", f"""<main class="wrap content narrow"><h1>審稿登入</h1>{warning}
<form class="panel" method="post" action="/review/login">
<label class="field"><span>審稿密碼</span><input type="password" name="password" autocomplete="current-password" required></label>
<button class="button">登入</button></form></main>""", 401 if message else 200)
            return
        with closing(self.server.connect()) as db:
            counts = {row["state"]: row["n"] for row in db.execute(
                "SELECT state, count(*) n FROM submissions GROUP BY state"
            )}
            pending = db.execute("SELECT * FROM submissions WHERE state='pending' ORDER BY id").fetchall()
        csrf = f'<input type="hidden" name="csrf" value="{e(session["csrf"])}">'
        cards = []
        products = self.server.products()
        for row in pending:
            sub = json.loads(row["payload"])
            target = products.get(sub["target"], {}).get("name", "新工具")
            url = f'<a href="{e(sub["url"])}" rel="noopener noreferrer">{e(sub["url"])}</a>' if sub["url"] else "未提供"
            cards.append(f"""<section class="panel review"><h2>{e(sub['name'])}</h2>
<p class="muted">{e(target)} · {e(sub['category'])} · {e(sub['stage'])}</p>
<p>{e(sub['summary'])}</p><h3>特色與優勢</h3><p class="pre">{e(sub['advantages'])}</p>
<h3>功能與使用情境</h3><p class="pre">{e(sub['description'])}</p><p>來源｜{url}</p>
<form method="post" action="/review/decision">{csrf}
<input type="hidden" name="id" value="{row['id']}">
<label class="field"><span>刊登內容</span><textarea name="advantages" maxlength="2400" required>{e(sub['advantages'])}</textarea><small>可直接修訂特色後再核准。</small></label>
<div class="actions"><button class="button" name="decision" value="approved">核准並刊登</button>
<button class="button danger" name="decision" value="rejected" formnovalidate>退回</button></div></form></section>""")
        self.render("投稿審稿", f"""<main class="wrap content narrow"><h1>投稿審稿</h1>
<p class="plain">待審 {len(pending)} · 已核准 {counts.get('approved', 0)} · 已退回 {counts.get('rejected', 0)}</p>
{''.join(cards) or '<p class="notice">目前沒有待審投稿。</p>'}
<form method="post" action="/review/logout">{csrf}<button class="button secondary">登出</button></form></main>""")

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        if not 0 < size <= MAX_POST:
            self.error(400, "資料大小有誤。")
            return
        origin = self.headers.get("Origin")
        if origin and origin != "http://" + self.headers.get("Host", ""):
            self.error(403, "表單來源不符。")
            return
        values = {key: val[0].strip() for key, val in parse_qs(
            self.rfile.read(size).decode("utf-8", errors="replace"), keep_blank_values=True
        ).items()}
        path = urlsplit(self.path).path
        if path == "/submit":
            self.submit(values)
        elif path == "/review/login":
            self.login(values)
        elif path in {"/review/decision", "/review/logout"}:
            self.manage(path, values)
        else:
            self.error(404, "找不到這個頁面。")

    def submit(self, values):
        data = {key: values.get(key, "") for key in (*FIELDS, "target", "category", "stage")}
        for key, (label, limit) in FIELDS.items():
            if len(data[key]) > limit or (key != "url" and not data[key]):
                self.form(data, f"請確認「{label}」的內容與字數。", 400)
                return
        if (data["category"] not in CATEGORIES or data["stage"] not in STAGES
                or (data["target"] and data["target"] not in self.server.products())
                or (data["url"] and not external(data["url"]))):
            self.form(data, "請核對投稿項目、分類、狀態及網址。", 400)
            return
        with closing(self.server.connect()) as db, db:
            db.execute("INSERT INTO submissions (payload) VALUES (?)", (json.dumps(data, ensure_ascii=False),))
        self.redirect("/submit/received")

    def login(self, values):
        if not hmac.compare_digest(values.get("password", "").encode(), self.server.password.encode()):
            self.review("審稿密碼不正確。")
            return
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        now = int(time.time())
        with closing(self.server.connect()) as db, db:
            db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
            db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token, csrf, now + SESSION_AGE))
        self.redirect("/review", self.cookie(token, SESSION_AGE))

    def manage(self, path, values):
        session = self.session()
        if not session or not hmac.compare_digest(session["csrf"].encode(), values.get("csrf", "").encode()):
            self.error(403, "請先登入審稿。")
            return
        if path == "/review/logout":
            with closing(self.server.connect()) as db, db:
                db.execute("DELETE FROM sessions WHERE token=?", (session["token"],))
            self.redirect("/review", self.cookie("", 0))
            return
        decision = values.get("decision")
        advantages = values.get("advantages", "")
        if decision not in {"approved", "rejected"} or (decision == "approved" and not 0 < len(advantages) <= 2400):
            self.error(400, "審稿決定或刊登內容無效。")
            return
        with closing(self.server.connect()) as db, db:
            row = db.execute("SELECT payload FROM submissions WHERE id=? AND state='pending'",
                             (values.get("id"),)).fetchone()
            if row:
                data = json.loads(row["payload"])
                if decision == "approved":
                    data["advantages"] = advantages
                db.execute("UPDATE submissions SET state=?, payload=? WHERE id=? AND state='pending'",
                           (decision, json.dumps(data, ensure_ascii=False), values.get("id")))
        self.redirect("/review")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=Path, default=ROOT / "directory.sqlite3")
    args = parser.parse_args()
    password = os.environ.get("GONGJU_REVIEW_PASSWORD") or secrets.token_urlsafe(18)
    # A generated password belongs to this local server run only.
    if not os.environ.get("GONGJU_REVIEW_PASSWORD"):
        print(f"本機審稿密碼：{password}", flush=True)
    with Directory(("127.0.0.1", args.port), args.db, password) as server:
        print(f"工具目錄：http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
