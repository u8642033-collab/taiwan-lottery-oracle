const form = document.getElementById("recommendForm");
const resultPanel = document.getElementById("resultPanel");

// 產生推薦按鈕加 loading 狀態
form.addEventListener("submit", () => {
  const btn = form.querySelector("button.primary");
  btn.disabled = true;
  btn.textContent = "占卜中…";
  if (resultPanel) {
    resultPanel.innerHTML = `
      <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:320px;gap:20px;color:var(--muted)">
        <div style="font-size:48px;animation:spin 2s linear infinite">☯</div>
        <p style="font-size:14px;letter-spacing:2px">AI 解讀中，請稍候…</p>
      </div>
      <style>@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}</style>`;
  }
});

document.getElementById("updateData").addEventListener("click", async () => {
  const btn = document.getElementById("updateData");
  btn.disabled = true;
  btn.textContent = "更新中…";
  try {
    const r = await fetch("/api/update-data", { method: "POST" });
    const data = await r.json();
    btn.textContent = data.ok ? "更新完成" : "更新失敗";
  } catch (e) {
    btn.textContent = "更新失敗";
  } finally {
    setTimeout(() => { btn.disabled = false; btn.textContent = "更新資料"; }, 3000);
  }
});

document.getElementById("copyResult").addEventListener("click", async () => {
  const text = resultPanel ? resultPanel.innerText : "";
  await navigator.clipboard.writeText(text || "台灣彩券推薦與易經占卜助手：僅供娛樂參考，不保證中獎。");
});
