// Logic only: Node VM + DOM doubles. Not a browser, touch, or audio test.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf8').split('fetch("/api/status")')[0];
function harness(){
 const els={},calls=[],bodies={};
 const el=id=>els[id]??=( {dataset:{},classList:{add(){},remove(){},toggle(){}},textContent:'',appendChild(){},addEventListener(){},getAttribute(){return ''}} );
 const ctx={console,Number,Boolean,String,Error,Math,Date,AbortSignal,Promise,setTimeout(f){Promise.resolve().then(f)},clearInterval(){},setInterval(){},document:{body:{dataset:{shots:4,firstCountdown:5,countdown:3,token:'T'}},hidden:false,querySelector:el,querySelectorAll:()=>[],createElement:()=>el('created')},fetch:()=>Promise.resolve({ok:true,json:async()=>({})})};
 ctx.window=ctx;vm.createContext(ctx);vm.runInContext(source,ctx);
 ctx.calls=calls;ctx.bodies=bodies;vm.runInContext('show=(name)=>calls.push("screen:"+name);',ctx);
 return {ctx,calls,els,run:s=>vm.runInContext(s,ctx)};
}
// Default fake server: session ok, framing ok, countdown checks ok, shots numbered.
const SERVER=`n=0;post=async(url,body)=>{calls.push(url);bodies[url]=body;
 if(url==="/api/session")return {sid:"s"};
 if(url.endsWith("/frame"))return frame(url);
 if(url.endsWith("/check"))return check(url);
 if(url.endsWith("/shot"))return shot(url);
 if(url.endsWith("/retake")){n--;return {index:body.index}}
 return {index:n,url:"x",photo_url:"x",qr_url:"q"}};
 frame=()=>({framed:true});check=()=>({ready:true});shot=()=>({index:++n,url:"u"+n});`;
const count=(h,suffix)=>h.calls.filter(x=>x.endsWith(suffix)).length;
(async()=>{
 // 1. normal: consent sent, 4 shots, each countdown monitored, auto-accepted previews, result.
 let h=harness();h.run(SERVER);h.run('state.consent=true;state.mode="group"');
 await h.ctx.runSession();
 assert.equal(count(h,'/shot'),4);assert(h.calls.includes('/api/session/s/finish'));assert(h.calls.includes('screen:result'));
 assert.equal(h.ctx.bodies['/api/session'].consent,true);assert.equal(h.ctx.bodies['/api/session'].mode,'group');
 assert.equal(count(h,'/check'),5+3*3,'every countdown second is rechecked');
 // 2. framing never succeeds: bounded wait/guide loop, no shot, back home.
 h=harness();h.run(SERVER+'frame=()=>({framed:false,reason:"no_person",hint:"들어와 주세요"})');
 await h.ctx.runSession();assert(!h.calls.some(x=>x.endsWith('/shot')));assert(h.calls.includes('screen:home'));
 assert(count(h,'/frame')>1,'waits and guides instead of failing on the first attempt');
 // 3. person absent first, then present: same session continues.
 h=harness();h.run(SERVER+'let f=0;frame=()=>(++f<3?{framed:false,reason:"no_person"}:{framed:true})');
 await h.ctx.runSession();assert.equal(count(h,'/shot'),4);assert(h.calls.includes('screen:result'));
 // 4. cancelled run during countdown: no shot.
 h=harness();h.run(SERVER+'countdown=async()=>{runGeneration++}');await h.ctx.runSession();assert(!h.calls.some(x=>x.endsWith('/shot')));
 // 5. 3-2-1 speech.
 h=harness();let spoken=[];h.ctx.speechSynthesis={cancel(){},speak(u){spoken.push(u.text)}};h.ctx.SpeechSynthesisUtterance=function(t){this.text=t};await h.ctx.countdown(3,()=>{});assert.deepEqual(spoken,['3','2','1']);
 // 6. subject leaves during countdown: speech cancelled, countdown aborted, reframe, then shot.
 h=harness();h.run(SERVER+'let c=0;check=()=>({ready:++c!==2,hint:"벗어남"})');let cancels=0;h.ctx.speechSynthesis={cancel(){cancels++},speak(){}};
 await h.ctx.runSession();
 const first=h.calls.slice(0,h.calls.indexOf('/api/session/s/shot'));
 assert.equal(first.filter(x=>x.endsWith('/frame')).length,2,'reframed once before shot 1');
 assert.equal(count(h,'/shot'),4);assert(cancels>0);assert(h.calls.includes('screen:result'));
 // 7. shutter-time recheck fails (code reframe): reframe instead of ending the session.
 h=harness();h.run(SERVER+'let s=0;shot=()=>{if(++s===1){const e=new Error("벗어남");e.code="reframe";throw e}return {index:++n,url:"u"+n}}');
 await h.ctx.runSession();assert.equal(count(h,'/shot'),5);assert(h.calls.includes('screen:result'));
 // 8. reframe limit: always leaving -> stop, home, no shot.
 h=harness();h.run(SERVER+'check=()=>({ready:false,hint:"벗어남"})');
 await h.ctx.runSession();assert.equal(count(h,'/shot'),0);assert.equal(count(h,'/frame'),4);assert(h.calls.includes('screen:home'));
 // 9. preview retake: shot 2 retaken once, still 4 accepted shots.
 h=harness();h.run(SERVER+'let r=0;const orig=reviewShot;reviewShot=async(shot,can,cr)=>(shot.index===2&&r++===0?"retake":orig(shot,can,cr))');
 await h.ctx.runSession();assert.equal(count(h,'/retake'),1);assert.equal(h.ctx.bodies['/api/session/s/retake'].index,2);
 assert.equal(count(h,'/shot'),5);assert(h.calls.includes('screen:result'));
 // 10. retake limit: retake button disabled after MAX_RETAKES.
 h=harness();h.run(SERVER+'const seen=[];reviewShot=async(shot,can)=>{seen.push(can);return can&&shot.index===1?"retake":"accept"};globalThis.seen=seen');
 await h.ctx.runSession();assert.deepEqual(h.ctx.seen.slice(0,3),[true,true,false]);assert.equal(count(h,'/retake'),2);
 // 11. shutter sound is fail-safe without an audio device.
 h=harness();h.ctx.unlockAudio();h.ctx.clickSound();
 // 12-14. print: first request plain, any later request is an explicit reprint (server requires it).
 const printHarness=(statusFor)=>{const h=harness();const sent=[];h.ctx.sent=sent;
  h.run('state.sid="s";post=async(url,body)=>{sent.push(JSON.stringify(body));if(globalThis.failPost){globalThis.failPost=false;throw new Error("network")}return {job_id:"j"}}');
  h.ctx.fetch=async()=>({json:async()=>statusFor()});return {h,sent,btn:h.els['#btn-print']};};
 let p=printHarness(()=>({status:'done',message:'완료'}));
 await p.h.ctx.triggerPrint();assert.equal(p.btn.textContent,'한 장 더 인쇄');assert.equal(p.btn.disabled,false);
 await p.h.ctx.triggerPrint();assert.deepEqual(p.sent,['{}','{"reprint":true}']);
 p=printHarness(()=>({status:'error',message:'용지 없음'}));
 await p.h.ctx.triggerPrint();assert.equal(p.btn.textContent,'용지 확인 후 다시 인쇄');assert.equal(p.btn.disabled,false);
 await p.h.ctx.triggerPrint();assert.deepEqual(p.sent,['{}','{"reprint":true}']);
 p=printHarness(()=>({status:'done'}));p.h.ctx.failPost=true;
 await p.h.ctx.triggerPrint();assert.equal(p.btn.textContent,'용지 확인 후 다시 인쇄');
 await p.h.ctx.triggerPrint();assert.deepEqual(p.sent,['{}','{"reprint":true}'],'a lost response may have printed: retry is explicit');
 console.log('14 UI logic cases passed: normal, wait/guide loop, late arrival, cancel, speech, countdown reframe, shutter recheck reframe, reframe limit, retake, retake limit, silent audio fallback, print then extra copy, print error then reprint, lost print response then reprint. No browser rendering/audio/printer claim.');
})().catch(e=>{console.error(e);process.exit(1)});
