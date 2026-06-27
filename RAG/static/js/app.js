/**
 * RAG 知识库前端 — 对接 FastAPI /api/upload、/api/upload/batch、/api/chat
 */

const $ = (sel) => document.querySelector(sel);

function apiBase() {
  const v = $("#api-base").value.trim();
  return v ? v.replace(/\/$/, "") : "";
}

async function api(path, options = {}) {
  const url = `${apiBase()}${path}`;
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.detail || (typeof data.detail === "string" ? data.detail : JSON.stringify(data));
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return data;
}

// ---------- 导航 ----------

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const panel = btn.dataset.panel;
    $("#panel-chat").hidden = panel !== "chat";
    $("#panel-upload").hidden = panel !== "upload";
  });
});

// ---------- 健康检查 ----------

async function checkHealth() {
  const el = $("#stat-health");
  try {
    await api("/api/health");
    el.textContent = "● 服务正常";
    el.className = "stat ok";
  } catch {
    el.textContent = "● 无法连接 API";
    el.className = "stat";
  }
}

checkHealth();
$("#api-base").addEventListener("change", checkHealth);

// ---------- 上传 ----------

function logUpload(html, ok = true) {
  const log = $("#upload-log");
  const div = document.createElement("div");
  div.className = `log-item ${ok ? "ok" : "err"}`;
  div.innerHTML = html;
  log.prepend(div);
}

function setupDropzone(zoneId, inputId, multiple) {
  const zone = $(zoneId);
  const input = $(inputId);

  zone.addEventListener("click", () => input.click());

  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    if (e.dataTransfer.files.length) {
      input.files = e.dataTransfer.files;
      handleFiles(input.files, multiple);
    }
  });

  input.addEventListener("change", () => {
    if (input.files.length) handleFiles(input.files, multiple);
    input.value = "";
  });
}

async function handleFiles(fileList, batch) {
  const autoIngest = $("#auto-ingest").checked;
  const files = Array.from(fileList);

  if (batch) {
    await uploadBatch(files, autoIngest);
  } else if (files[0]) {
    await uploadSingle(files[0], autoIngest);
  }
}

async function uploadSingle(file, autoIngest) {
  const form = new FormData();
  form.append("file", file);
  const params = new URLSearchParams({
    auto_ingest: autoIngest,
    include_content: "false",
  });

  try {
    logUpload(`<strong>${escapeHtml(file.name)}</strong>上传中…`, true);
    const data = await api(`/api/upload?${params}`, { method: "POST", body: form });

    if (data.ingested) {
      logUpload(
        `<strong>${escapeHtml(data.filename)}</strong>成功 · ${data.char_count} 字 · ${data.num_chunks} 块已入库`,
        true
      );
    } else if (data.ingest_error) {
      logUpload(
        `<strong>${escapeHtml(data.filename)}</strong>解析成功但入库失败：${escapeHtml(data.ingest_error)}`,
        false
      );
    } else {
      logUpload(
        `<strong>${escapeHtml(data.filename)}</strong>解析成功 · ${data.char_count} 字（未入库）`,
        true
      );
    }
  } catch (e) {
    logUpload(`<strong>${escapeHtml(file.name)}</strong>${escapeHtml(e.message)}`, false);
  }
}

async function uploadBatch(files, autoIngest) {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const params = new URLSearchParams({
    auto_ingest: autoIngest,
    include_content: "false",
  });

  try {
    logUpload(`<strong>批量上传 ${files.length} 个文件</strong>处理中…`, true);
    const data = await api(`/api/upload/batch?${params}`, { method: "POST", body: form });

    logUpload(
      `<strong>批量完成</strong>成功 ${data.success_count}/${data.total} · 共 ${data.total_chunks} 块入库`,
      data.failed_count === 0
    );

    data.results.forEach((r) => {
      if (r.status === "success") {
        const line = r.ingested
          ? `${r.filename} · ${r.num_chunks} 块`
          : `${r.filename} · 未入库${r.ingest_error ? "：" + r.ingest_error : ""}`;
        logUpload(`<strong>${escapeHtml(line)}</strong>`, r.ingested);
      } else {
        logUpload(`<strong>${escapeHtml(r.filename)}</strong>${escapeHtml(r.error || "失败")}`, false);
      }
    });
  } catch (e) {
    logUpload(`<strong>批量上传失败</strong>${escapeHtml(e.message)}`, false);
  }
}

setupDropzone("#dropzone-single", "#file-single", false);
setupDropzone("#dropzone-batch", "#file-batch", true);

// ---------- 对话 ----------

const messagesEl = $("#messages");
const form = $("#chat-form");
const input = $("#question-input");
const sendBtn = $("#btn-send");

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 160) + "px";
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

function clearWelcome() {
  const w = messagesEl.querySelector(".welcome");
  if (w) w.remove();
}

function appendMessage(role, text, sources = null) {
  clearWelcome();
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = text;
  wrap.appendChild(bubble);

  if (sources && sources.length) {
    const srcWrap = document.createElement("div");
    srcWrap.className = "sources";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "sources-toggle";
    toggle.textContent = `查看 ${sources.length} 条引用来源`;
    const list = document.createElement("div");
    list.className = "sources-list";

    toggle.addEventListener("click", () => {
      list.classList.toggle("open");
      toggle.textContent = list.classList.contains("open")
        ? "收起引用来源"
        : `查看 ${sources.length} 条引用来源`;
    });

    sources.forEach((s, i) => {
      const card = document.createElement("div");
      card.className = "source-card";
      card.innerHTML = `
        <div class="source-meta">[${i + 1}] ${escapeHtml(s.filename)} · 块 ${s.chunk_index} · 相关度 ${(s.score * 100).toFixed(1)}%</div>
        <div class="source-text">${escapeHtml(s.text)}</div>
      `;
      list.appendChild(card);
    });

    srcWrap.appendChild(toggle);
    srcWrap.appendChild(list);
    wrap.appendChild(srcWrap);
  }

  messagesEl.appendChild(wrap);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return wrap;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = input.value.trim();
  if (!question) return;

  input.value = "";
  input.style.height = "auto";
  appendMessage("user", question);

  const loading = appendMessage("assistant", "正在检索并生成回答…");
  loading.classList.add("loading");
  sendBtn.disabled = true;

  try {
    const data = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    loading.remove();
    appendMessage("assistant", data.answer, data.sources);
  } catch (err) {
    loading.querySelector(".msg-bubble").textContent = `出错：${err.message}`;
    loading.classList.remove("loading");
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
});

function escapeHtml(str) {
  if (!str) return "";
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}
