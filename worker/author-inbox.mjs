const allowedOrigin = "https://jobdone-cc.github.io";
const maxBodyBytes = 20000;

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

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin");
    const headers = { "Cache-Control": "no-store", "Vary": "Origin",
      "X-Content-Type-Options": "nosniff" };
    if (origin === allowedOrigin) headers["Access-Control-Allow-Origin"] = allowedOrigin;
    const reply = (value, status = 200) => Response.json(value, { status, headers });

    if (new URL(request.url).pathname !== "/submit") return reply({ error: "無此頁面。" }, 404);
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
    const { id, target, product_name, message, url } = data ?? {};
    if (typeof id !== "string" || !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(id)
        || typeof target !== "string" || !/^[a-z0-9-]{0,80}$/.test(target)
        || typeof product_name !== "string" || !product_name.trim() || product_name.length > 100
        || typeof message !== "string" || !message.trim() || message.length > 3000
        || typeof url !== "string" || url.length > 800 || !validUrl(url.trim())) {
      return reply({ error: "請核對工具名稱、留言長度和連結。" }, 400);
    }
    try {
      await env.DB.prepare(
        "INSERT INTO author_submissions (id, tool_id, product_name, message, source_url) VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING"
      ).bind(id, target, product_name.trim(), message.trim(), url.trim()).run();
    } catch {
      return reply({ error: "目前無法確認留言已送達，請重試。" }, 503);
    }
    return reply({ received: true }, 201);
  },
};
