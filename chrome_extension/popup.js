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
  statusNode.classList.toggle("error", isError);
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

// Runs in the page world so the request uses the site's current session.
async function inspectPage(expected) {
  const url = new URL(location.href);
  const match = url.pathname.match(/^\/video\/(BV[a-zA-Z0-9]{10}|av\d+)\/?$/);
  const parts = url.searchParams.getAll("p");
  const p = Number(parts[0] ?? 1);
  const changed = "视频或分 P 已切换，等待播放器稳定后重新读取。";
  if (!match || !Number.isSafeInteger(p) || p < 1 || parts.length > 1) return {error: changed};
  const id = match[1];
  const clean = value => String(value || "").replace(/\s+/g, " ").trim();
  function verify(info) {
    const player = window.player?.getVideoInfo?.() || {};
    const title = clean(document.querySelector("h1.video-title, h1")?.textContent);
    const playing = document.querySelector(".bpx-state-multi-active-item[data-cid]")?.dataset.cid;
    const active = document.querySelector("#multi_page .cur-list li.on a, #multi_page li.on a");
    const activeP = active?.href && new URL(active.href, url).searchParams.get("p");
    if (location.href !== url.href || (title && title !== clean(info.title)) ||
        (player.bvid && player.bvid !== info.bvid) ||
        (player.aid && Number(player.aid) !== info.aid) ||
        (player.cid && Number(player.cid) !== info.cid) ||
        (activeP && Number(activeP) !== p) ||
        (playing && Number(playing) !== info.cid) ||
        (!playing && !player.cid && (!title || (info.multi && Number(activeP) !== p)))) {
      throw Error(changed);
    }
  }
  async function query(path, params) {
    const res = await fetch("https://api.bilibili.com/x/" + path + "?" + new URLSearchParams(params),
      {credentials: "include", cache: "no-store", signal: AbortSignal.timeout(10000)});
    const json = await res.json();
    if (!res.ok || json.code !== 0 || !json.data) throw Error(json.message || "视频信息请求失败");
    return json.data;
  }
  try {
    if (expected) {
      if (p !== expected.p || url.href !== expected.href) throw Error(changed);
      verify(expected);
      return {ok:true};
    }
    const view = await query("web-interface/view", id.startsWith("BV") ? {bvid:id} : {aid:id.slice(2)});
    const page = view.pages?.find(item => item.page === p);
    if (!page?.cid || !view.title || !view.bvid || !view.aid ||
        (id !== view.bvid && id !== "av" + view.aid)) throw Error(changed);
    const info = {title:view.title, bvid:view.bvid, aid:view.aid, cid:page.cid,
      multi:view.pages.length > 1, p, part:page.part, href:url.href};
    verify(info);
    const data = await query("player/playurl", {bvid:info.bvid, cid:info.cid, qn:127, fnval:4048, fourk:1, fnver:0});
    verify(info);
    if (data.cid && Number(data.cid) !== info.cid) throw Error(changed);
    return {info, dash:data.dash, uploader:view.owner?.name || "", pubdate:view.pubdate};
  } catch (error) {
    return {error:error.message};
  }
}

function buildPlan({info, dash, uploader, pubdate}) {
  // Validate every candidate including mirrors, which the downloader retries independently.
  function urls(item) {
    const candidates = [item.baseUrl || item.base_url, ...(item.backupUrl || item.backup_url || [])];
    const valid = candidates.filter(value => {
      try {
        const url = new URL(value);
        return url.protocol === "https:" && url.pathname.split("/").pop().match(/^(\d+)(?:_nb\d+)?-/)?.[1] === String(info.cid);
      } catch { return false; }
    });
    return {baseUrl:valid[0], backupUrl:valid.slice(1)};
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

  const videos = (dash?.video || [])
    .map((video, index) => ({
      index,
      id: video.id,
      width: video.width,
      height: video.height,
      frameRate: video.frameRate || video.frame_rate || "",
      codecs: video.codecs || "",
      bandwidth: video.bandwidth || 0,
      ...urls(video),
      mimeType: video.mimeType || video.mime_type || "",
    }))
    .filter((video) => video.baseUrl);

  const audios = (dash?.audio || [])
    .map((audio, index) => ({
      index,
      id: audio.id,
      codecs: audio.codecs || "",
      bandwidth: audio.bandwidth || 0,
      ...urls(audio),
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

  const title = info.title + (info.multi ? " · P" + info.p + " " + info.part : "");
  return {
    info, source:"chrome-current-page",
    metadata:{title, uploader, id:info.bvid, cid:info.cid, playlist_index:info.p,
      upload_date:pubdate ? new Date(pubdate * 1000).toISOString().slice(0,10).replaceAll("-", "") : ""},
    referer:info.href,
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

let busy = false;
const heading = document.getElementById("title");

function updateModeControls() {
  const mode = modeSelect.value;
  readPageButton.disabled = busy;
  modeSelect.disabled = busy;
  qualitySelect.disabled = busy || mode === "audio" || !currentPagePlan;
  downloadPageButton.disabled = busy || !currentPagePlan ||
    (mode !== "video" && !currentPagePlan.audio) ||
    (mode !== "audio" && !currentPagePlan.formats.length);
}

async function snapshot(tab, expected = null) {
  const [frame] = await chrome.scripting.executeScript({
    target:{tabId:tab.id}, world:"MAIN", func:inspectPage, args:[expected],
  });
  const now = await activeBilibiliTab();
  if (!frame?.result || now.id !== tab.id || now.url !== tab.url || now.status === "loading" ||
      (expected || frame.result.info)?.href !== tab.url || (expected && !frame.result.ok)) {
    throw Error(frame?.result?.error || "页面已变化，请重新读取。");
  }
  return frame.result;
}

async function freshPlan() {
  const tab = await activeBilibiliTab();
  const plan = buildPlan(await snapshot(tab));
  if (!plan.formats.length && !plan.audio) throw Error("无法确认音视频轨所属分 P，请刷新页面后重试。");
  return {...plan, tab};
}

function resetPlan() {
  currentPagePlan = null;
  qualitySelect.innerHTML = "";
  heading.textContent = "待读取视频";
}

async function readCurrentPage() {
  if (busy) return;
  busy = true;
  resetPlan();
  updateModeControls();
  setStatus("正在核对标题与分 P…");
  try {
    currentPagePlan = await freshPlan();
    const {metadata, formats, audio} = currentPagePlan;
    heading.textContent = metadata.title + " · " + metadata.id;
    renderPageFormats(currentPagePlan);
    setStatus(formats.length && audio ? "已核对当前视频" : "部分轨道无法确认，仅开放已验证的模式。");
  } catch (error) {
    resetPlan();
    setStatus(error.message, true);
  } finally {
    busy = false;
    updateModeControls();
  }
}

function trackKey(track) {
  return track && JSON.stringify([track.id, track.codecs, track.width, track.height, track.frameRate]);
}

async function downloadCurrentPage() {
  if (busy || !currentPagePlan || !portInput.reportValidity()) return;
  busy = true;
  updateModeControls();
  try {
    const mode = modeSelect.value;
    const old = currentPagePlan;
    const target = old.formats[Number(qualitySelect.value)];
    setStatus("正在重新核对当前视频和音视频轨…");
    await chrome.storage.local.set({port:localPort()});
    const plan = await freshPlan();
    const selectedFormat = plan.formats.find(f => trackKey(f.video) === trackKey(target?.video));
    if (!old || old.tab.id !== plan.tab.id || JSON.stringify(old.info) !== JSON.stringify(plan.info) ||
        (mode !== "audio" && !selectedFormat) ||
        (mode !== "video" && (!plan.audio || trackKey(old.audio) !== trackKey(plan.audio)))) {
      throw Error("视频、分 P 或清晰度已变化。请重新读取并确认标题。");
    }
    await snapshot(plan.tab, plan.info);
    if (old !== currentPagePlan) throw Error("页面已切换，请重新读取。");
    const response = await fetch(`http://127.0.0.1:${localPort()}/api/page-download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: plan.source,
        mode,
        metadata: plan.metadata,
        referer: plan.referer,
        qualityLabel: mode === "audio" ? "audio only" : selectedFormat.label,
        selected: {
          video: mode === "audio" ? undefined : selectedFormat.video,
          audio: mode === "video" ? undefined : plan.audio,
        },
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "本机应用拒绝了当前页下载任务。");
    }
    setStatus(`成功：任务 ${data.taskId} 已创建。可回到 app 的 WebUI 任务页查看进度。`);
  } catch (error) {
    resetPlan();
    setStatus(error.message === "Failed to fetch" ? "请检查网络、本机 WebUI 和端口，再重新读取。" : error.message, true);
  } finally {
    busy = false;
    updateModeControls();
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
  readCurrentPage();
});

downloadPageButton.disabled = true;
readPageButton.addEventListener("click", readCurrentPage);
downloadPageButton.addEventListener("click", downloadCurrentPage);
modeSelect.addEventListener("change", updateModeControls);
sendButton.addEventListener("click", sendCookies);
chrome.tabs.onUpdated.addListener((id, change) => {
  if (currentPagePlan?.tab.id === id && ((change.url && change.url !== currentPagePlan.tab.url) || change.status === "loading")) {
    resetPlan();
    updateModeControls();
    setStatus("页面已变化，请重新读取。", true);
  }
});
