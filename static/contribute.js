"use strict";

const form = document.querySelector("#author-submission");
const result = document.querySelector("#submission-result");
const choice = form.elements.namedItem("target");
const product = form.elements.namedItem("product_name");
const newTool = document.querySelector("#new-tool");
const toolChoice = document.querySelector("#tool-choice");
const selectedTool = document.querySelector("#selected-tool");
const back = document.querySelector("#back-to-tool");
const submit = form.querySelector('button[type="submit"]');
const requested = new URLSearchParams(location.search).get("target");
const matched = [...choice.options].find((option) => option.value && option.value === requested);
const imageInput = document.querySelector("#submission-images");
const previews = document.querySelector("#image-previews");
const images = [];
const maxImages = 3;
const maxImageBytes = 550000;
let preparingImages = false;
let previousContent;
let requestId;

function selectTool() {
  newTool.hidden = Boolean(choice.value);
  product.required = !choice.value;
}
if (matched) {
  choice.value = matched.value;
  toolChoice.hidden = true;
  selectedTool.hidden = false;
  selectedTool.textContent = matched.text;
  back.href = `tools/${encodeURIComponent(matched.value)}.html`;
  back.textContent = "返回工具頁";
}
choice.addEventListener("change", selectTool);
selectTool();

function showResult(text) {
  result.textContent = text;
  result.hidden = false;
}

async function encodeImage(file) {
  if (file.size > 20 * 1024 * 1024) throw new Error("請選擇 20 MB 以下的圖片。");
  const bitmap = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  try {
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = canvas.getContext("2d", { alpha: false });
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    for (const quality of [0.86, 0.72, 0.55, 0.35]) {
      const image = canvas.toDataURL("image/jpeg", quality);
      if (image.length <= Math.ceil(maxImageBytes / 3) * 4 + 23) return image;
    }
    throw new Error("圖片壓縮後仍太大，請縮小後再試。");
  } finally {
    bitmap.close();
  }
}

function renderPreviews() {
  previews.replaceChildren();
  images.forEach((source, index) => {
    const item = document.createElement("li");
    const image = document.createElement("img");
    image.src = source;
    image.alt = `附件 ${index + 1}`;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "移除";
    remove.setAttribute("aria-label", `移除附件 ${index + 1}`);
    remove.addEventListener("click", () => {
      images.splice(index, 1);
      renderPreviews();
      imageInput.focus();
    });
    item.append(image, remove);
    previews.append(item);
  });
  previews.hidden = images.length === 0;
}

async function addImages(files) {
  if (form.hidden || preparingImages || submit.disabled || !files.length) return;
  if (files.length + images.length > maxImages) {
    showResult("每次最多可附 3 張圖片。");
    return;
  }
  preparingImages = true;
  submit.disabled = true;
  result.hidden = true;
  try {
    for (const file of files) images.push(await encodeImage(file));
  } catch (error) {
    showResult(error.name === "Error" ? error.message : "無法讀取圖片，請改用 JPEG、PNG 或 WebP。");
  } finally {
    renderPreviews();
    imageInput.value = "";
    preparingImages = false;
    submit.disabled = false;
  }
}

imageInput.addEventListener("change", () => addImages([...imageInput.files]));
document.addEventListener("paste", (event) => {
  const clipboard = event.clipboardData;
  const files = [...(clipboard?.files ?? [])].filter((file) => file.type.startsWith("image/"));
  if (!files.length) {
    for (const item of clipboard?.items ?? []) {
      if (item.kind === "file" && item.type.startsWith("image/")) {
        const file = item.getAsFile();
        if (file) files.push(file);
      }
    }
  }
  if (!files.length || form.hidden) return;
  event.preventDefault();
  addImages(files);
});

if (form.dataset.endpoint && window.crypto?.randomUUID) {
  form.hidden = false;
} else {
  showResult("留言服務目前無法使用，請稍後再試。");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (submit.disabled) return;

  const fields = Object.fromEntries(new FormData(form));
  const body = {
    target: choice.value,
    product_name: choice.value ? choice.selectedOptions[0].text : fields.product_name.trim(),
    message: fields.message.trim(),
    url: fields.url.trim(),
    images: [...images],
  };
  if (!body.product_name || (!body.message && !body.images.length)) {
    showResult("請填寫工具名稱，並留下文字或附上圖片。");
    return;
  }

  const turnstileToken = fields["cf-turnstile-response"];
  if (!turnstileToken) {
    showResult("請先完成人機驗證。若驗證未顯示，請重新整理頁面。");
    return;
  }

  const content = JSON.stringify(body);
  if (content !== previousContent) {
    previousContent = content;
    requestId = crypto.randomUUID();
  }
  submit.disabled = true;
  submit.textContent = "送出中…";
  result.hidden = true;
  try {
    const response = await fetch(form.dataset.endpoint, {
      method: "POST",
      credentials: "omit",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, id: requestId, turnstile_token: turnstileToken }),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok || data?.received !== true) {
      showResult(data?.error || "目前無法確認留言已送達，請重試。");
      return;
    }
    form.reset();
    images.length = 0;
    previousContent = undefined;
    renderPreviews();
    form.hidden = true;
    document.querySelector("#submission-intro").hidden = true;
    showResult("已收到留言，等待編輯審閱。");
    result.focus();
  } catch {
    showResult("目前無法確認留言已送達，請重試。");
  } finally {
    if (!form.hidden) {
      submit.disabled = false;
      submit.textContent = "送出留言";
      window.turnstile?.reset();
    }
  }
});
