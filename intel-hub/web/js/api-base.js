/* 外部情报平台 — API 基础路径 */

// 本机开发：直连 8100
// 生产部署：与前端同域 /api
const API_BASE = (() => {
  if (window.location.port === "8100" || window.location.hostname === "127.0.0.1") {
    return "http://127.0.0.1:8100/api";
  }
  return "/api";
})();

async function api(path, opts = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...opts.headers },
    ...opts,
  });
  if (!res.ok) {
    console.error(`API ${path} 失败: ${res.status}`);
    return null;
  }
  return res.json();
}
