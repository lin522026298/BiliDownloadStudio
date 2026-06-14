const portInput = document.getElementById("port");
const sendButton = document.getElementById("send");
const readPageButton = document.getElementById("read-page");
const downloadPageButton = document.getElementById("download-page");
const modeSelect = document.getElementById("mode");
const qualitySelect = document.getElementById("quality");
const statusNode = document.getElementById("status");

let currentPagePlan = null;

const cookieQueries = [
  { domain: "bilibili.com" },
  { domain: ".bilibili.com" },
  { url: "https://www.bilibili.com/" },
  { url: "https://api.bilibili.com/" },
  { url: "https://passport.bilibili.com/" },
];

function setStatus(message, isError = false) {
  statusNode.textContent = message;
  statusNode.style.color = isError ? "#b42318" : "#0f6b4f";
}

function localPort() {
  return Number(portInput.value || 8765);
}

function cookieKey(cookie) {
  return `${cookie.domain}\n${cookie.path}\n${cookie.name}\n${cookie.storeId || ""}`;
}

async function collectBilibiliCookies() {
  const byKey = new Map();
  for (const query of cookieQueries) {
    const cookies = await chrome.cookies.getAll(query);
    for (const cookie of cookies) {
      const domain = (cookie.domain || "").replace(/^\./, "");
      if (domain === "bilibili.com" || domain.endsWith(".bilibili.com")) {
        byKey.set(cookieKey(cookie), cookie);
      }
    }
  }
  return [...byKey.values()];
}

async function activeBilibiliTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !/^https:\/\/www\.bilibili\.com\/video\//.test(tab.url || "")) {
    throw new Error("请先切到已登录的 B 站视频页面，再打开这个扩展。");
  }
  return tab;
}

function extractBiliPagePlan() {
  function parseAssignedJson(scriptText, marker) {
    const start = scriptText.indexOf(marker);
    if (start < 0) return null;
    const jsonStart = scriptText.indexOf("{", start);
    if (jsonStart < 0) return null;
    let depth = 0;
    let inString = false;
    let escape = false;
    for (let i = jsonStart; i < scriptText.length; i += 1) {
      const ch = scriptText[i];
      if (inString) {
        if (escape) escape = false;
        else if (ch === "\\") escape = true;
        else if (ch === "\"") inString = false;
        continue;
      }
      if (ch === "\"") inString = true;
      else if (ch === "{") depth += 1;
      else if (ch === "}") {
        depth -= 1;
        if (depth === 0) return JSON.parse(scriptText.slice(jsonStart, i + 1));
      }
    }
    return null;
  }

  function fpsValue(video) {
    const match = String(video.frameRate || "").match(/(\d+(?:\.\d+)?)/);
    return match ? Number(match[1]) : 0;
  }

  function codecRank(video) {
    if (/avc1/i.test(video.codecs || "")) return 0;
    if (/hev|hvc/i.test(video.codecs || "")) return 1;
    if (/av01/i.test(video.codecs || "")) return 2;
    return 3;
  }

  function formatLabel(video) {
    const fps = fpsValue(video);
    const codec = String(video.codecs || "").split(".")[0] || "codec";
    const fpsText = fps >= 50 ? "60" : fps ? String(Math.round(fps)) : "";
    return `${video.width || "?"}x${video.height || "?"}${fpsText ? ` / ${fpsText}fps` : ""} / ${codec} / id ${video.id}`;
  }

  function cleanText(value) {
    return String(value || "").replace(/\s+/g, " ").trim();
  }

  function firstText(...values) {
    for (const value of values) {
      const text = cleanText(value);
      if (text) return text;
    }
    return "";
  }

  function textFromSelector(selector) {
    const node = document.querySelector(selector);
    return node ? cleanText(node.textContent) : "";
  }

  const scripts = Array.from(document.scripts).map((script) => script.textContent || "");
  const playinfo = scripts.map((text) => parseAssignedJson(text, "window.__playinfo__=")).find(Boolean);
  const initial = scripts.map((text) => parseAssignedJson(text, "window.__INITIAL_STATE__=")).find(Boolean);
  const data = playinfo && playinfo.data;
  const dash = data && data.dash;
  if (!dash || !Array.isArray(dash.video) || !Array.isArray(dash.audio)) {
    throw new Error("当前页面没有找到 DASH 播放清单。请刷新视频页并确认能正常播放。");
  }

  const videos = dash.video
    .map((video, index) => ({
      index,
      id: video.id,
      width: video.width,
      height: video.height,
      frameRate: video.frameRate || video.frame_rate || "",
      codecs: video.codecs || "",
      bandwidth: video.bandwidth || 0,
      baseUrl: video.baseUrl || video.base_url || "",
      backupUrl: video.backupUrl || video.backup_url || [],
      mimeType: video.mimeType || video.mime_type || "",
    }))
    .filter((video) => video.baseUrl);

  const audios = dash.audio
    .map((audio, index) => ({
      index,
      id: audio.id,
      codecs: audio.codecs || "",
      bandwidth: audio.bandwidth || 0,
      baseUrl: audio.baseUrl || audio.base_url || "",
      backupUrl: audio.backupUrl || audio.backup_url || [],
      mimeType: audio.mimeType || audio.mime_type || "",
    }))
    .filter((audio) => audio.baseUrl)
    .sort((a, b) => (b.bandwidth || 0) - (a.bandwidth || 0));

  videos.sort((a, b) => (
    (b.height || 0) - (a.height || 0)
    || fpsValue(b) - fpsValue(a)
    || codecRank(a) - codecRank(b)
    || (b.bandwidth || 0) - (a.bandwidth || 0)
  ));

  const videoData = (initial && initial.videoData) || {};
  const uploader = firstText(
    videoData.owner && videoData.owner.name,
    videoData.owner && videoData.owner.uname,
    videoData.author,
    initial && initial.upData && initial.upData.name,
    initial && initial.upData && initial.upData.uname,
    Array.isArray(videoData.staff) && videoData.staff[0] && videoData.staff[0].name,
    document.querySelector('meta[name="author"]')?.getAttribute("content"),
    textFromSelector(".up-name"),
    textFromSelector(".up-info-name"),
    textFromSelector(".username"),
    textFromSelector("a[href*='space.bilibili.com']")
  );
  const title = firstText(
    videoData.title,
    document.querySelector('meta[property="og:title"]')?.getAttribute("content"),
    document.querySelector('meta[name="title"]')?.getAttribute("content"),
    document.title
  ).replace(/_哔哩哔哩_bilibili$/, "");
  return {
    source: "chrome-page-playinfo",
    metadata: {
      title,
      id: videoData.bvid || location.pathname.match(/BV[0-9A-Za-z]+/)?.[0] || "",
      uploader,
      upload_date: videoData.pubdate ? new Date(videoData.pubdate * 1000).toISOString().slice(0, 10).replaceAll("-", "") : "",
      ext: "mp4",
    },
    referer: location.href,
    acceptDescription: data.accept_description || [],
    acceptQuality: data.accept_quality || [],
    audio: audios[0],
    formats: videos.map((video) => ({ label: formatLabel(video), video })),
  };
}

function renderPageFormats(plan) {
  qualitySelect.innerHTML = "";
  plan.formats.forEach((format, index) => {
    const option = document.createElement("option");
    option.value = String(index);
    option.textContent = format.label;
    qualitySelect.appendChild(option);
  });
  qualitySelect.value = "0";
  updateModeControls();
}

function updateModeControls() {
  const audioOnly = modeSelect.value === "audio";
  qualitySelect.disabled = audioOnly;
}

async function readCurrentPage() {
  readPageButton.disabled = true;
  downloadPageButton.disabled = true;
  setStatus("正在读取当前 B 站视频页的播放清单...");
  try {
    const tab = await activeBilibiliTab();
    await chrome.storage.local.set({ port: localPort() });
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: extractBiliPagePlan,
    });
    currentPagePlan = result.result;
    if (!currentPagePlan || !currentPagePlan.formats.length || !currentPagePlan.audio) {
      throw new Error("没有读取到可下载的视频/音频轨。请确认视频已经开始播放。");
    }
    renderPageFormats(currentPagePlan);
    downloadPageButton.disabled = false;
    setStatus(`已读取 ${currentPagePlan.formats.length} 个清晰度，默认选择最高可用。`);
  } catch (error) {
    currentPagePlan = null;
    qualitySelect.innerHTML = "";
    setStatus(error.message || String(error), true);
  } finally {
    readPageButton.disabled = false;
  }
}

async function downloadCurrentPage() {
  if (!currentPagePlan) {
    await readCurrentPage();
  }
  if (!currentPagePlan) return;
  downloadPageButton.disabled = true;
  try {
    const index = Number(qualitySelect.value || 0);
    const selectedFormat = currentPagePlan.formats[index] || currentPagePlan.formats[0];
    const mode = modeSelect.value || "full";
    setStatus("正在把当前页下载任务发送到本机应用...");
    const response = await fetch(`http://127.0.0.1:${localPort()}/api/page-download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: currentPagePlan.source,
        mode,
        metadata: currentPagePlan.metadata,
        referer: currentPagePlan.referer,
        qualityLabel: mode === "audio" ? "audio only" : selectedFormat.label,
        selected: {
          video: mode === "audio" ? undefined : selectedFormat.video,
          audio: mode === "video" ? undefined : currentPagePlan.audio,
        },
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "本机应用拒绝了当前页下载任务。");
    }
    setStatus(`成功：任务 ${data.taskId} 已创建。可回到 app 的 WebUI 任务页查看进度。`);
  } catch (error) {
    setStatus(error.message || String(error), true);
  } finally {
    downloadPageButton.disabled = false;
  }
}

async function sendCookies() {
  sendButton.disabled = true;
  setStatus("正在读取 Chrome 中的 B 站 Cookie...");
  try {
    await chrome.storage.local.set({ port: localPort() });
    const cookies = await collectBilibiliCookies();
    if (!cookies.length) {
      throw new Error("没有读取到 B 站 Cookie。请确认 Chrome 已登录 B 站，并刷新一次 bilibili.com。");
    }
    setStatus(`读取到 ${cookies.length} 个 Cookie，正在发送到本机应用...`);
    const response = await fetch(`http://127.0.0.1:${localPort()}/api/import-cookies`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: "chrome-extension", cookies }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "本机应用拒绝了 Cookie。");
    }
    setStatus(`成功：已保存 ${data.cookieCount} 个 B 站 Cookie。回到应用重新解析即可。`);
  } catch (error) {
    setStatus(error.message || String(error), true);
  } finally {
    sendButton.disabled = false;
  }
}

chrome.storage.local.get({ port: 8765 }, ({ port }) => {
  portInput.value = port;
});

downloadPageButton.disabled = true;
readPageButton.addEventListener("click", readCurrentPage);
downloadPageButton.addEventListener("click", downloadCurrentPage);
modeSelect.addEventListener("change", updateModeControls);
sendButton.addEventListener("click", sendCookies);
