const allowedOrigin = "https://jobdone-cc.github.io";
const workerOrigin = "https://gongju-author-inbox.jobdone-cc.workers.dev";
const maxImageBytes = 550000;
const maxBodyBytes = 2250000;
const uuid = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

async function readBody(stream) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let size = 0;
  let body = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) return JSON.parse(body + decoder.decode());
    size += value.byteLength;
    if (size > maxBodyBytes) {
      await reader.cancel();
      throw new RangeError("Request body too large");
    }
    body += decoder.decode(value, { stream: true });
  }
}

function validUrl(value) {
  if (!value) return true;
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password;
  } catch {
    return false;
  }
}

function decodeImage(value) {
  const prefix = "data:image/jpeg;base64,";
  if (typeof value !== "string" || !value.startsWith(prefix)
      || value.length > prefix.length + 4 * Math.ceil(maxImageBytes / 3)) {
    throw new TypeError("Invalid image");
  }
  const bytes = Uint8Array.from(atob(value.slice(prefix.length)), (character) => character.charCodeAt(0));
  if (bytes.length < 6 || bytes.length > maxImageBytes
      || bytes[0] !== 255 || bytes[1] !== 216 || bytes[2] !== 255
      || bytes.at(-2) !== 255 || bytes.at(-1) !== 217) {
    throw new TypeError("Invalid JPEG");
  }
  return bytes.buffer;
}

async function confirmHuman(token, secret) {
  if (!secret) throw new Error("Missing Turnstile secret");
  const response = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    body: new URLSearchParams({ secret, response: token }),
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new Error("Turnstile service unavailable");
  const result = await response.json();
  if (result["error-codes"]?.some((code) => code === "internal-error" || code === "invalid-input-secret")) {
    throw new Error("Turnstile service or configuration error");
  }
  return result.success === true && result.hostname === new URL(allowedOrigin).hostname
    && result.action === "author_submission";
}

async function authorized(request, secret) {
  if (!secret) return false;
  const header = request.headers.get("Authorization") ?? "";
  const token = header.startsWith("Bearer ") ? header.slice("Bearer ".length) : "";
  if (!token) return false;
  const encoder = new TextEncoder();
  const [given, expected] = await Promise.all([
    crypto.subtle.digest("SHA-256", encoder.encode(token)),
    crypto.subtle.digest("SHA-256", encoder.encode(secret)),
  ]);
  const a = new Uint8Array(given);
  const b = new Uint8Array(expected);
  let difference = 0;
  for (let index = 0; index < a.length; index++) difference |= a[index] ^ b[index];
  return difference === 0;
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin");
    const headers = { "Cache-Control": "no-store", "Vary": "Origin",
      "X-Content-Type-Options": "nosniff" };
    if (origin === allowedOrigin) headers["Access-Control-Allow-Origin"] = allowedOrigin;
    const reply = (value, status = 200) => Response.json(value, { status, headers });

    const requestUrl = new URL(request.url);
    const path = requestUrl.pathname;
    if (request.method === "GET" && path === "/submissions") {
      if (!env.ADMIN_TOKEN) return reply({ error: "服務未設定。" }, 503);
      if (!await authorized(request, env.ADMIN_TOKEN)) {
        return reply({ error: "未授權。" }, 401);
      }
      const status = requestUrl.searchParams.get("status") ?? "pending";
      if (!["pending", "published", "rejected"].includes(status)) {
        return reply({ error: "狀態參數有誤。" }, 400);
      }
      const requested = Number.parseInt(requestUrl.searchParams.get("limit") ?? "50", 10);
      const limit = Number.isFinite(requested) ? Math.min(50, Math.max(1, requested)) : 50;
      const { results } = await env.DB.prepare(
        "SELECT id, tool_id, product_name, message, source_url, status, record_kind, received_at FROM author_submissions WHERE status = ? ORDER BY received_at ASC, id ASC LIMIT ?"
      ).bind(status, limit).all();
      const images = new Map(results.map((row) => [row.id, []]));
      if (results.length) {
        const placeholders = results.map(() => "?").join(", ");
        const { results: pictures } = await env.DB.prepare(
          `SELECT submission_id, token, preview_url FROM author_submission_images WHERE submission_id IN (${placeholders}) ORDER BY submission_id, token`
        ).bind(...results.map((row) => row.id)).all();
        for (const picture of pictures) {
          images.get(picture.submission_id)?.push(
            picture.preview_url || workerOrigin + "/attachment/" + picture.token
          );
        }
      }
      return reply({
        submissions: results.map((row) => ({ ...row, images: images.get(row.id) ?? [] })),
      });
    }
    if (request.method === "GET" && path === "/submission-count") {
      const hour = 3600000;
      const end = new Date(Math.floor(Date.now() / hour) * hour);
      const start = new Date(end.getTime() - hour);
      const iso = (date) => date.toISOString().replace(".000Z", "Z");
      const row = await env.DB.prepare(
        "SELECT COUNT(*) AS count FROM author_submissions WHERE received_at >= ? AND received_at < ? AND status = 'pending' AND record_kind = 'public_unverified'"
      ).bind(iso(start), iso(end)).first();
      return reply({ start_utc: start.toISOString(), end_utc: end.toISOString(), pending: row.count });
    }
    if (request.method === "GET" && path.startsWith("/attachment/")) {
      const token = path.slice("/attachment/".length);
      if (!uuid.test(token)) return reply({ error: "找不到圖片。" }, 404);
      const row = await env.DB.prepare("SELECT jpeg FROM author_submission_images WHERE token = ?").bind(token).first();
      if (!row) return reply({ error: "找不到圖片。" }, 404);
      return new Response(new Uint8Array(row.jpeg), { headers: { ...headers,
        "Content-Type": "image/jpeg", "Content-Disposition": 'inline; filename="attachment.jpg"',
        "Content-Security-Policy": "default-src 'none'", "Referrer-Policy": "no-referrer",
        "X-Robots-Tag": "noindex, nofollow",
      } });
    }
    if (path !== "/submit") return reply({ error: "無此頁面。" }, 404);
    if (origin !== allowedOrigin) return reply({ error: "表單來源不符。" }, 403);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: {
        ...headers, "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "POST",
      } });
    }
    if (request.method !== "POST") return reply({ error: "僅接受留言送出。" }, 405);
    if (!request.body || !request.headers.get("Content-Type")?.startsWith("application/json")) {
      return reply({ error: "表單格式有誤。" }, 415);
    }

    let data;
    try {
      data = await readBody(request.body);
    } catch {
      return reply({ error: "表單格式或長度有誤。" }, 400);
    }
    const { id, target, product_name, message, url, images = [] } = data ?? {};
    if (typeof id !== "string" || !uuid.test(id)
        || typeof target !== "string" || !/^[a-z0-9-]{0,80}$/.test(target)
        || typeof product_name !== "string" || !product_name.trim() || product_name.length > 100
        || typeof message !== "string" || message.length > 3000
        || !Array.isArray(images) || images.length > 3 || (!message.trim() && !images.length)
        || typeof url !== "string" || url.length > 800 || !validUrl(url.trim())) {
      return reply({ error: "請核對工具名稱、留言長度和連結。" }, 400);
    }
    let pictures;
    try {
      pictures = images.map(decodeImage);
    } catch {
      return reply({ error: "圖片格式或大小有誤，請重新選擇圖片。" }, 400);
    }
    const token = data.turnstile_token;
    if (typeof token !== "string" || !token.trim() || token.length > 2048) {
      return reply({ error: "請先完成人機驗證。" }, 403);
    }
    try {
      if (!await confirmHuman(token, env.TURNSTILE_SECRET_KEY)) {
        return reply({ error: "人機驗證未通過或已過期，請重新驗證後再送出。" }, 403);
      }
    } catch {
      return reply({ error: "人機驗證服務目前無法使用，請稍後重試。" }, 503);
    }
    try {
      const submission = env.DB.prepare(
        "INSERT INTO author_submissions (id, tool_id, product_name, message, source_url) VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING"
      ).bind(id, target, product_name.trim(), message.trim(), url.trim());
      const attachments = pictures.map((jpeg) => {
        const token = crypto.randomUUID();
        return env.DB.prepare(
          "INSERT INTO author_submission_images (token, submission_id, product_name, preview_url, jpeg) SELECT ?, ?, ?, ?, ? WHERE changes() = 1"
        ).bind(token, id, product_name.trim(), workerOrigin + "/attachment/" + token, jpeg);
      });
      await env.DB.batch([submission, ...attachments]);
    } catch {
      return reply({ error: "目前無法確認留言已送達，請重試。" }, 503);
    }
    return reply({ received: true }, 201);
  },
};
