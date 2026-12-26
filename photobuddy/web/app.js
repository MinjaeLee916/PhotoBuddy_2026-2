'use strict';
const $ = id => document.getElementById(id);
let state, token, lastEvent = null, lastSession = null, sound = false, audio;
let toastTimer, imageBusy = false, lastPhoto, lastPrint;
const labels = {IDLE:'대기', ALIGNING:'구도 정렬', SETTLING:'안정 확인', COUNTDOWN:'카운트다운', CAPTURING:'저장 중', PREVIEW:'촬영 완료', STOPPED:'정지', ERROR:'확인 필요', LIFTING:'모의 승강'};
function toast(message) { $('toast').textContent = message; $('toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').hidden = true, 4500); }
function cancelAudio() { if ('speechSynthesis' in window) window.speechSynthesis.cancel(); }
function speak(text) {
  if (!sound || document.hidden || !('speechSynthesis' in window)) return;
  cancelAudio(); const utterance = new SpeechSynthesisUtterance(text); utterance.lang = 'ko-KR'; utterance.rate = 1.25; window.speechSynthesis.speak(utterance);
}
function clickSound() {
  if (!sound || document.hidden || !audio) return;
  const oscillator = audio.createOscillator(), gain = audio.createGain(), now = audio.currentTime;
  oscillator.type = 'triangle'; oscillator.frequency.setValueAtTime(850,now); oscillator.frequency.exponentialRampToValueAtTime(180,now+.09);
  gain.gain.setValueAtTime(.12,now); gain.gain.exponentialRampToValueAtTime(.001,now+.12);
  oscillator.connect(gain); gain.connect(audio.destination); oscillator.start(now); oscillator.stop(now+.13);
}
async function command(action, data={}) {
  try {
    const response = await fetch('/api/command', {method:'POST',headers:{'Content-Type':'application/json','X-PhotoBuddy-Token':token || ''},body:JSON.stringify({action,...data})});
    const result = await response.json(); if(!response.ok) throw Error(result.error);
    render(result); return result;
  } catch(error) { toast(error.message); return null; }
}
function render(s) {
  if(state && s.csrf_token===state.csrf_token && s.revision<state.revision) return;
  if(state && s.csrf_token!==state.csrf_token) {lastEvent=null;lastSession=null;cancelAudio();}
  state = s; token = s.csrf_token;
  $('connection').textContent = s.connected ? '로컬 연결' : '통신 단절';
  $('source').textContent = s.simulation ? 'SIMULATION' : 'CAMERA / OBSERVE';
  $('notice').textContent = s.simulation ? '모의 카메라 · 실물 모터 미연결 · 인화 파일 생성만 지원' : '실제 카메라 관찰 모드 · 구도는 수동 조정 · 실물 모터 미연결';
  $('live-label').textContent = s.simulation ? 'SYNTHETIC VIEW' : 'LIVE CAMERA';
  $('simulation-panel').hidden = !s.simulation; $('motion-panel').hidden = !s.simulation;
  $('state-badge').textContent = labels[s.state] || s.state;
  $('hint').textContent = s.camera_error || s.hint;
  $('pan-value').textContent = s.pan.toFixed(1)+'°'; $('tilt-value').textContent = s.tilt.toFixed(1)+'°';
  $('lift-value').textContent = s.simulation ? s.lift+' mm' : '미연결'; $('lock-value').textContent = s.locked === null ? '미연결' : s.locked ? '잠금' : '해제';
  const idle = ['IDLE','PREVIEW'].includes(s.state), ready = idle && !s.estop && s.connected;
  $('start').disabled = !ready; $('mode').disabled = !ready;
  for(const id of ['jog','lift','lock','unlock','back','forward']) $(id).disabled = !ready;
  $('mode').value = s.mode; $('view-mode').textContent = s.mode === 'full_body' ? '전신 프레이밍' : '상반신 프레이밍';
  $('countdown').hidden = !s.countdown; $('countdown').textContent = s.countdown || '';
  $('camera').alt = s.simulation ? '모의 카메라의 인물과 구도 가이드' : '카메라 영상과 구도 가이드';
  $('frame-status').textContent = s.camera_error ? '카메라 오류' : s.settings.frozen ? '영상 멈춤' : s.observation ? 'FRAME '+s.observation.frame_id : '영상 준비 중';
  const phase={ALIGNING:'align',SETTLING:'stable',COUNTDOWN:'count',CAPTURING:'save',PREVIEW:'save'}[s.state];
  document.querySelectorAll('[data-phase]').forEach(el=>el.classList.toggle('active',el.dataset.phase===phase));
  $('empty-result').hidden = !!s.photo; $('result').hidden = !s.photo;
  if(s.photo && lastPhoto!==s.photo) { $('photo').src=s.photo; $('download').href=s.photo; lastPhoto=s.photo; }
  $('print').disabled = s.state!=='PREVIEW' || s.print_status==='PREPARING'; $('retake').disabled = !ready; $('accept').disabled = s.state!=='PREVIEW';
  $('print-status').textContent = {IDLE:'대기',PREPARING:'변환 중',READY:'인화 파일 준비',ERROR:'변환 오류'}[s.print_status];
  $('print-download').hidden = !s.print_image; $('print-preview').hidden = !s.print_image;
  if(s.print_image && lastPrint!==s.print_image) { $('print-download').href=s.print_image; $('print-preview').src=s.print_image; lastPrint=s.print_image; }
  // Do not replay old events on first load/reload or after background tab throttling.
  if(lastSession!==null && lastSession!==s.session_id) cancelAudio();
  if(lastEvent!==null) for(const event of s.events) {
    if(event.id<=lastEvent) continue;
    if(event.kind==='cancel_audio') cancelAudio();
    if(event.session_id!==s.session_id) continue;
    if(event.kind==='countdown' && s.state==='COUNTDOWN' && event.value===s.countdown) speak({3:'삼',2:'이',1:'일'}[event.value] || String(event.value));
    if(event.kind==='shutter' && s.state==='PREVIEW') {clickSound(); speak('찰칵');}
  }
  lastEvent=s.events.length ? s.events.at(-1).id : 0; lastSession=s.session_id;
  $('events').replaceChildren(...s.events.slice(-8).reverse().map(event=>{
    const el=document.createElement('li'); el.textContent = '#'+event.id+' '+({countdown:'COUNT '+event.value,cancel_audio:'CANCEL',shutter:'CAPTURE SAVED'}[event.kind] || event.kind); return el;
  }));
  if(!s.events.length) {const li=document.createElement('li');li.textContent='READY · 촬영 대기';$('events').append(li);}
}
async function poll() {
  try {const r=await fetch('/api/state'); if(!r.ok) throw Error('서버 연결 오류'); render(await r.json());}
  catch(error) {$('connection').textContent='연결 끊김'; $('hint').textContent='서버 연결이 끊겼습니다'; cancelAudio(); lastEvent=null; for(const id of ['start','jog','lift','back','forward']) $(id).disabled=true;}
  setTimeout(poll,150);
}
function refreshImage() {
  if(!imageBusy && !document.hidden) {imageBusy=true; $('camera').src='/api/frame?t='+Date.now();}
  setTimeout(refreshImage,200);
}
$('camera').onload=$('camera').onerror=()=>{imageBusy=false;};
for(const action of ['start','stop','reset','cancel','retake','accept']) $(action).onclick=()=>command(action);
$('mode').onchange=()=>command('mode',{mode:$('mode').value});
$('print').onclick=()=>command('prepare_print');
$('jog').onclick=()=>command('jog',{pan:Number($('pan-input').value),tilt:Number($('tilt-input').value)});
$('lift').onclick=()=>command('lift',{height:Number($('height').value)});
$('lock').onclick=()=>command('lock',{locked:true}); $('unlock').onclick=()=>command('lock',{locked:false});
$('back').onclick=()=>command('drive',{speed:-.05}); $('forward').onclick=()=>command('drive',{speed:.05});
for(let h=0;h<=300;h+=25) {const option=document.createElement('option');option.value=h;option.textContent=h+' mm';$('height').append(option);}
for(const [id,key] of [['subject-x','x'],['subject-y','y'],['subject-height','height']]) {
  $(id).oninput=()=>$(id+'-out').textContent=$(id).value+'%';
  $(id).onchange=()=>command('simulation',{[key]:Number($(id).value)/100});
}
$('people').onchange=()=>command('simulation',{people:Number($('people').value)});
$('freeze').onchange=()=>command('simulation',{frozen:$('freeze').checked});
$('disconnect').onchange=()=>command('simulation',{connected:!$('disconnect').checked});
$('center').onclick=async()=>{
  if(!state) return;
  const x=Math.max(.05,Math.min(.95,.5+state.pan/100)), y=Math.max(.05,Math.min(.95,.5+state.tilt/100+state.lift/1500));
  await command('simulation',{x,y,height:.65,people:1});
  for(const [id,v] of [['subject-x',x],['subject-y',y],['subject-height',.65]]) {$(id).value=Math.round(v*100);$(id+'-out').textContent=Math.round(v*100)+'%';} $('people').value='1';
};
$('sound').onclick=async()=>{
  sound=!sound;
  if(sound) {try {audio=audio || new (window.AudioContext || window.webkitAudioContext)();await audio.resume();clickSound();} catch(e){toast('이 브라우저에서는 효과음을 사용할 수 없습니다');}}
  else cancelAudio();
  $('sound').textContent=sound?'소리 켜짐':'소리 켜기'; $('sound').setAttribute('aria-pressed',String(sound));
};
document.addEventListener('visibilitychange',()=>{if(document.hidden) cancelAudio();});
window.addEventListener('beforeunload',cancelAudio);
poll();refreshImage();
