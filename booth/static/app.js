// PhotoBuddy R22.3 태블릿/모니터 화면 흐름 (2026-10-15 설계도 기준)
// 시작 → 동의 → 모드·프레임 선택 →
//   [구도 정렬(대기·안내 반복, 안정화) → 카운트다운(매초 대상 재확인, 벗어나면 취소·재정렬)
//    → 플래시+셔터음+촬영 → 미리보기(확인 / 다시 찍기)] × 4 → 합성 → 결과 + QR + 58mm 인쇄 → 대기

const cfg = document.body.dataset;
const SHOTS = Number(cfg.shots);
const FIRST_COUNTDOWN = Number(cfg.firstCountdown);
const COUNTDOWN = Number(cfg.countdown);
const WAIT_LIMIT_MS = (Number(cfg.waitLimit) || 60) * 1000;
const FRAME_ATTEMPTS = Math.max(1, Math.ceil(WAIT_LIMIT_MS / 1000)); // each /frame call takes >= ~1 s on a real camera
const MAX_REFRAMES = Number(cfg.maxReframes ?? 3);
const REVIEW_SEC = Number(cfg.review ?? 5);
const MAX_RETAKES = cfg.maxRetakes === undefined ? 2 : Number(cfg.maxRetakes);
const AUTO_HOME_SEC = 90;

let runGeneration = 0;
const state = { layout: "strip", color: "white", mode: "portrait", sid: null, busy: false, printing: false, printRequested: false, consent: false };
const PRINT_LABEL = "영수증 사진 인쇄 (58mm)";
let autoHomeTimer = null;
let audioCtx = null;
let reviewChoice = null;

const $ = (sel) => document.querySelector(sel);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

class Reframe extends Error {}

function show(name) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  $(`#screen-${name}`).classList.add("active");
  $("#live").src = name === "shoot" ? "/stream" : "";
  if (name === "home") { resetHome(); cancelSpeech(); state.consent = false; }
}

async function post(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-PhotoBuddy-Token": cfg.token },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(12000),
  });
  const data = await res.json();
  if (!res.ok) { const err = new Error(data.error || res.statusText); err.code = data.code; throw err; }
  return data;
}

function showError(msg) {
  $("#error").textContent = msg;
  setTimeout(() => ($("#error").textContent = ""), 5000);
}

function setFramingBadge(msg, warn = false) {
  const el = $("#framing-badge");
  el.textContent = msg || "";
  el.classList.toggle("visible", Boolean(msg));
  el.classList.toggle("warn", Boolean(msg) && warn);
}

// --- 소리 -----------------------------------------------------------------
function cancelSpeech() { window.speechSynthesis?.cancel(); }

function speak(text) {
  if (document.hidden || !("speechSynthesis" in window)) return;
  try {
    const u = new SpeechSynthesisUtterance(String(text)); u.lang = "ko-KR";
    window.speechSynthesis.cancel(); window.speechSynthesis.speak(u);
  } catch (e) { /* 음성 실패는 촬영을 막지 않는다 (화면 숫자는 계속 표시) */ }
}

// 브라우저는 사용자 터치 뒤에만 소리를 허용하므로 시작 버튼에서 준비한다.
function unlockAudio() {
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    audioCtx.resume?.();
  } catch (e) { audioCtx = null; }
}

// 셔터음: 60ms 감쇠 노이즈. 플래시·촬영 요청과 같은 순간에 낸다.
function clickSound() {
  if (!audioCtx || document.hidden) return;
  try {
    const len = Math.floor(audioCtx.sampleRate * 0.06);
    const buf = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 4);
    const src = audioCtx.createBufferSource();
    const gain = audioCtx.createGain();
    gain.gain.value = 0.6; src.buffer = buf;
    src.connect(gain).connect(audioCtx.destination);
    src.start();
  } catch (e) { /* 소리 실패는 촬영을 막지 않는다 */ }
}

// --- 선택 화면 ---------------------------------------------------------------
function bindChoice(groupSel, key) {
  const initial = document.querySelector(`${groupSel} .selected`)?.dataset?.[key];
  if (initial) state[key] = initial;
  document.querySelectorAll(`${groupSel} button`).forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(`${groupSel} button`).forEach((b) => b.classList.remove("selected"));
      btn.classList.add("selected");
      state[key] = btn.dataset[key];
    });
  });
}
bindChoice("#mode-options", "mode");
bindChoice("#layout-options", "layout");
bindChoice("#color-options", "color");

document.querySelectorAll("[data-go]").forEach((b) =>
  b.addEventListener("click", () => show(b.dataset.go))
);
$("#btn-start").addEventListener("click", () => { unlockAudio(); show("consent"); });
$("#btn-consent").addEventListener("click", () => { state.consent = true; show("layout"); });
$("#btn-shoot").addEventListener("click", runSession);
$("#btn-print").addEventListener("click", triggerPrint);
$("#btn-accept").addEventListener("click", () => { reviewChoice = "accept"; });
$("#btn-retake").addEventListener("click", () => { reviewChoice = "retake"; });
$("#btn-cancel").addEventListener("click", async () => {
  ++runGeneration; cancelSpeech();
  try { if (state.sid) await post(`/api/session/${state.sid}/cancel`); } catch(e) { showError(e.message); }
  show("home");
});

// --- 촬영 흐름 ---------------------------------------------------------------

// 사람 없음 / 구도 불량이면 안내를 보여주며 다시 시도한다(대기·안내 반복).
// 서버는 구도가 안정화 시간 동안 유지되어야 framed=true를 준다.
async function frameUntilReady(sid, checkRun) {
  const deadline = Date.now() + WAIT_LIMIT_MS;
  for (let attempt = 0; attempt < FRAME_ATTEMPTS; attempt++) {
    checkRun();
    const fr = await post(`/api/session/${sid}/frame`);
    checkRun();
    if (fr.framed) { setFramingBadge(""); return fr; }
    setFramingBadge(fr.hint || "구도를 맞추는 중...", !["placement", "settling"].includes(fr.reason));
    if (fr.reason === "no_detector" || Date.now() >= deadline) break;
  }
  throw new Error("구도를 맞추지 못했어요 — 위치를 확인하고 다시 시작해 주세요");
}

// 카운트다운 동안 매초 대상을 다시 확인한다. 벗어나면 즉시 소리를 끊고 Reframe.
async function countdown(sec, checkRun, monitor) {
  const el = $("#countdown");
  try {
    for (let n = sec; n > 0; n--) {
      checkRun();
      el.textContent = n;
      el.classList.remove("pop");
      void el.offsetWidth;
      el.classList.add("pop");
      speak(n);
      const tick = sleep(1000);
      if (monitor && !(await monitor())) { cancelSpeech(); throw new Reframe("대상이 벗어나서 다시 맞출게요"); }
      await tick;
    }
  } finally {
    el.textContent = "";
  }
}

function flash() {
  const f = $("#flash");
  f.classList.remove("on");
  void f.offsetWidth;
  f.classList.add("on");
}

// 촬영 직후 미리보기: 확인 / 다시 찍기. 응답이 없으면 REVIEW_SEC 뒤 자동 확인.
async function reviewShot(shot, canRetake, checkRun) {
  reviewChoice = null;
  const box = $("#review");
  $("#review-img").src = shot.url;
  $("#btn-retake").disabled = !canRetake;
  box.hidden = false;
  try {
    for (let t = REVIEW_SEC * 10; t > 0 && !reviewChoice; t--) {
      checkRun();
      if (t % 10 === 0) $("#review-left").textContent = `(${t / 10})`;
      await sleep(100);
    }
  } finally {
    box.hidden = true;
    $("#review-left").textContent = "";
  }
  return reviewChoice === "retake" && canRetake ? "retake" : "accept";
}

async function captureOne(sid, index, checkRun) {
  const monitor = async () => {
    const r = await post(`/api/session/${sid}/check`);
    if (!r.ready) setFramingBadge(r.hint, true);
    return r.ready === true;
  };
  for (let reframes = 0; ; ) {
    await frameUntilReady(sid, checkRun);
    try {
      await countdown(index === 0 && reframes === 0 ? FIRST_COUNTDOWN : COUNTDOWN, checkRun, monitor);
      setFramingBadge("");
      checkRun();
      flash();
      clickSound();
      return await post(`/api/session/${sid}/shot`);
    } catch (e) {
      if (!(e instanceof Reframe) && e.code !== "reframe") throw e;
      cancelSpeech();
      if (++reframes > MAX_REFRAMES) throw new Error("대상이 계속 벗어나서 촬영을 멈췄어요");
      setFramingBadge(e.message || "다시 맞출게요", true);
    }
  }
}

async function runSession() {
  if (state.busy) return;
  const generation = ++runGeneration;
  state.busy = true;
  const checkRun = () => { if (generation !== runGeneration) throw new Error("촬영 취소됨"); };
  try {
    const { sid } = await post("/api/session", { layout: state.layout, color: state.color, mode: state.mode, consent: state.consent });
    state.sid = sid;
    $("#thumbs").innerHTML = "";
    $("#print-status").textContent = "";
    state.printRequested = false;
    $("#btn-print").disabled = false;
    $("#btn-print").textContent = PRINT_LABEL;
    show("shoot");
    await sleep(600);

    const retakes = [];
    for (let i = 0; i < SHOTS; ) {
      $("#shot-count").textContent = `${i + 1} / ${SHOTS}`;
      const shot = await captureOne(sid, i, checkRun);
      checkRun();
      const used = retakes[i] || 0;
      if (await reviewShot(shot, used < MAX_RETAKES, checkRun) === "retake") {
        await post(`/api/session/${sid}/retake`, { index: shot.index });
        retakes[i] = used + 1;
        continue;  // 같은 번호를 구도 정렬부터 다시
      }
      const t = document.createElement("img");
      t.src = shot.url;
      $("#thumbs").appendChild(t);
      i++;
    }

    show("processing");
    const result = await post(`/api/session/${sid}/finish`);
    checkRun();
    $("#final").src = result.photo_url;
    $("#qr").src = result.qr_url;
    show("result");
    startAutoHome();
  } catch (e) {
    setFramingBadge("");
    cancelSpeech();
    showError(`문제가 생겼어요: ${e.message}`);
    show("home");
  } finally {
    state.busy = false;
  }
}

// The server refuses a second print for a session unless {reprint: true} is sent
// (a failed or unconfirmed job may already have used paper). After the first
// request the button is relabelled so a repeat print is always an explicit choice.
async function triggerPrint() {
  if (!state.sid || state.printing) return;
  state.printing = true;
  const btn = $("#btn-print");
  const st = $("#print-status");
  const reprint = state.printRequested;
  state.printRequested = true; // set before sending: a lost response may still have reached the printer
  let outcome = "uncertain";
  btn.disabled = true;
  st.textContent = "영수증 프린터로 전송 중...";
  try {
    const job = await post(`/api/session/${state.sid}/print`, reprint ? { reprint: true } : {});
    for (let k = 0; k < 40; k++) {
      await sleep(400);
      const res = await fetch(`/api/print/${job.job_id}`, {signal: AbortSignal.timeout(4000)});
      const cur = await res.json();
      st.textContent = cur.message || cur.error || "";
      if (cur.status === "done" || cur.status === "error") { outcome = cur.status; break; }
    }
    if (outcome === "uncertain") st.textContent = "처리 중 — 다시 인쇄하기 전에 용지와 프린터를 확인하세요";
  } catch (e) {
    st.textContent = `인쇄 결과 확인 필요: ${e.message}`;
  } finally {
    state.printing = false;
    btn.disabled = false;
    btn.textContent = outcome === "done" ? "한 장 더 인쇄" : "용지 확인 후 다시 인쇄";
  }
}

function startAutoHome() {
  let left = AUTO_HOME_SEC;
  clearInterval(autoHomeTimer);
  $("#auto-home").textContent = `(${left})`;
  autoHomeTimer = setInterval(() => {
    left -= 1;
    $("#auto-home").textContent = `(${left})`;
    if (left <= 0) show("home");
  }, 1000);
}

function resetHome() {
  clearInterval(autoHomeTimer);
  $("#auto-home").textContent = "";
}

fetch("/api/status")
  .then((r) => r.json())
  .then((s) => ($("#debug").textContent = `cam: ${s.camera} · printer: ${s.printer} · ${s.base_url}`))
  .catch(() => {});

document.addEventListener("visibilitychange", () => { if(document.hidden) cancelSpeech(); });

async function cameraHealth() {
  try {
    const r=await fetch('/api/status',{signal:AbortSignal.timeout(2000)});
    const s=await r.json();
    if(!r.ok || !s.camera_health.healthy) throw new Error('카메라 새 영상 없음');
    $('#camera-health').textContent='';
    if(state.busy && $('#live').getAttribute('src')==='') $('#live').src='/stream';
  } catch(e) { $('#camera-health').textContent='영상 연결 확인 필요'; }
  setTimeout(cameraHealth,1000);
}
cameraHealth();
