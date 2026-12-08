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
  };
  if (!body.product_name || !body.message) {
    showResult("請填寫工具名稱及留言內容。");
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
      body: JSON.stringify({ ...body, id: requestId }),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok || data?.received !== true) {
      showResult(data?.error || "目前無法確認留言已送達，請重試。");
      return;
    }
    form.reset();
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
    }
  }
});
