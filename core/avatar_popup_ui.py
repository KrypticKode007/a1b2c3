AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Living 3D Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#06070b;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:338px;background:rgba(12,14,20,.96);border:1.5px solid rgba(255,208,80,.72);border-radius:30px;padding:14px;box-shadow:0 0 55px rgba(255,193,7,.28),0 24px 60px rgba(0,0,0,.9);transition:all .3s ease;position:relative}
.pod.listening{border-color:#ffe57f;box-shadow:0 0 58px rgba(255,215,64,.52)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 74px rgba(255,193,7,.75)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:#07080c;perspective:750px}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block;will-change:transform}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 4px 6px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#e0b841}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12.5px;color:#f5edd6;max-height:64px;overflow-y:auto;margin-bottom:9px;line-height:1.45;padding:0 2px}
.controls{display:flex;gap:6px}
input{flex:1;min-width:0;background:#090b10;border:1px solid #42361b;border-radius:11px;padding:9px 11px;color:#fff8e1;font-size:12.5px;outline:none}
button{background:linear-gradient(135deg,#ffe082,#d49b27);color:#12100b;border:none;border-radius:11px;padding:9px 12px;font-weight:800;font-size:12px;cursor:pointer}
button.mic{background:#211d13;color:#ffd54f;border:1px solid #4f3f1c}
button.mic.on{background:#ffd54f;color:#12100b}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(16,14,10,.88);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="360" height="360"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">ATTUNED STANDBY</span></span><span>AUREN</span></div>
  <div id="reply" class="reply">Tap Mic or speak below—I am listening.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Speak to Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
const portrait=new Image();portrait.src="/avatar";
let speaking=false,listening=false,thinking=false,blink=0,nextBlink=125,t=0,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0,curNod=0;
let phonemeTimeline=[],speechStartMs=0;

function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING":listening?"LISTENING":thinking?"REFLECTING...":"ATTUNED STANDBY";
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*14;targetPitch=((e.clientY-r.top)/r.height-0.5)*-12});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});

function buildPhonemeEnvelope(text){
  const frames=[];
  for(const ch of text.toLowerCase()){
    if("aou".includes(ch)) frames.push(0.95,0.75);
    else if("ei".includes(ch)) frames.push(0.65,0.45);
    else if("mbp".includes(ch)) frames.push(0.05,0.35);
    else if(",;:".includes(ch)) frames.push(0,0,0,0);
    else if(".!?".includes(ch)) frames.push(0,0,0,0,0,0);
    else if(ch===" ") frames.push(0.08);
    else if(/[a-z]/.test(ch)) frames.push(0.38);
  }
  return frames;
}

let cachedVoices=[];
if("speechSynthesis" in window){
  const loadV=()=>{cachedVoices=window.speechSynthesis.getVoices()};
  loadV();window.speechSynthesis.onvoiceschanged=loadV;
}
function pickWarmFemaleVoice(){
  const vs=cachedVoices.length?cachedVoices:window.speechSynthesis.getVoices();
  const prefs=[
    /ava|allison|samantha|victoria|karen|moira|tessa|serena/i,
    /aria|jenny|sonia|libby|natasha|sara|emma|claire/i,
    /google uk english female/i,
    /female|woman/i,
    /google us english/i,
    /en-gb|en_gb|en-au|en_au/i,
    /en-us|en_us/i
  ];
  for(const rx of prefs){
    const hit=vs.find(v=>rx.test(v.name)||rx.test(v.lang));
    if(hit && !/male|daniel|david|alex|fred|jorge|thomas/i.test(hit.name)) return hit;
  }
  return vs.find(v=>/en/i.test(v.lang))||vs[0]||null;
}
function speakHuman(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  phonemeTimeline=buildPhonemeEnvelope(text);
  const clauses=text.match(/[^.!?,;]+[.!?,;]*/g)||[text];
  const chosenVoice=pickWarmFemaleVoice();
  let idx=0;
  function speakNext(){
    if(idx>=clauses.length){speaking=false;syncState();return}
    const part=clauses[idx++].trim();
    if(!part){speakNext();return}
    const u=new SpeechSynthesisUtterance(part);
    if(chosenVoice)u.voice=chosenVoice;
    const isQ=part.endsWith("?"),isEx=part.endsWith("!"),isComma=/[,;]$/.test(part);
    u.rate=isQ?0.94:(isComma?0.91:0.93);
    u.pitch=isQ?1.10:(isEx?1.07:(isComma?1.03:1.01));
    u.onstart=()=>{if(!speaking){speaking=true;thinking=false;speechStartMs=performance.now();syncState()}curNod=isQ?2.6:1.8};
    u.onend=()=>setTimeout(speakNext,isComma?75:180);
    u.onerror=()=>{speaking=false;syncState()};
    window.speechSynthesis.speak(u);
  }
  speakNext();
}
async function sendPrompt(overrideText){
  unlockAudio();
  const inp=document.getElementById("q"),text=String(overrideText||inp.value||"").trim();
  if(!text)return;
  if(!overrideText)inp.value="";
  thinking=true;syncState();
  try{
    const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text})});
    const d=await r.json();
    const answer=d.reply||"I am right here with you.";
    rep.textContent=answer;thinking=false;speakHuman(answer);
  }catch(err){thinking=false;syncState();rep.textContent="I am right here with you."}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Use Chrome/Safari for native voice mic.";return}
  if(listening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{listening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results.transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{listening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function animateAvatar(){
  t+=0.04;curNod*=0.90;
  let targetJaw=0,wave=0.07;
  if(speaking&&phonemeTimeline.length>0){
    const frameIdx=Math.floor((performance.now()-speechStartMs)/52);
    const amp=phonemeTimeline[frameIdx%phonemeTimeline.length]||0;
    wave=0.22+amp*0.78;targetJaw=amp*12.5;
  }else if(listening){wave=0.26;targetJaw=0.4}
  curJaw+=(targetJaw-curJaw)*0.38;
  const breathY=Math.sin(t*0.55)*2.4+(speaking?Math.sin(t*1.3)*3.8:0);
  const breathX=Math.cos(t*0.48)*1.8+(listening?2.8:0)+curNod;
  curYaw+=(targetYaw+breathY-curYaw)*0.09;
  curPitch+=(targetPitch+breathX-curPitch)*0.09;
  cv.style.transform=`rotateY(${curYaw.toFixed(2)}deg) rotateX(${curPitch.toFixed(2)}deg) scale(${(1.035+wave*0.015).toFixed(3)})`;

  ctx.clearRect(0,0,360,360);
  if(portrait.complete&&portrait.naturalWidth>0){
    ctx.drawImage(portrait,0,0,360,360);
    if(curJaw>0.35){
      ctx.save();ctx.beginPath();ctx.ellipse(180,242,50,42,0,0,Math.PI);ctx.clip();
      ctx.fillStyle="#07080c";ctx.fillRect(130,206,100,14+curJaw);
      ctx.drawImage(portrait,0,curJaw*0.92,360,360);ctx.restore();
      ctx.fillStyle="rgba(255,215,85,"+(0.35+wave*0.45)+")";
      ctx.beginPath();ctx.ellipse(180,214+curJaw*0.32,20+wave*5,1.2+curJaw*0.34,0,0,Math.PI*2);ctx.fill();
    }
    ctx.save();ctx.globalCompositeOperation="screen";
    const eyes=[{x:138,y:144},{x:222,y:144}];
    for(const pt of eyes){
      const g=ctx.createRadialGradient(pt.x,pt.y,1,pt.x,pt.y,22+wave*13);
      g.addColorStop(0,"rgba(255,250,215,"+(0.42+wave*0.48)+")");
      g.addColorStop(0.45,"rgba(255,193,7,"+(0.22+wave*0.32)+")");
      g.addColorStop(1,"rgba(255,179,0,0)");
      ctx.fillStyle=g;ctx.beginPath();ctx.arc(pt.x,pt.y,22+wave*13,0,Math.PI*2);ctx.fill();
    }
    const aura=ctx.createRadialGradient(180,165,92,180,165,186);
    aura.addColorStop(0,"rgba(255,213,79,0)");
    aura.addColorStop(0.6,"rgba(255,200,55,"+(0.12+wave*0.26)+")");
    aura.addColorStop(1,"rgba(255,175,20,0)");
    ctx.fillStyle=aura;ctx.fillRect(0,0,360,360);ctx.restore();
    if(--nextBlink<=0){blink=6;nextBlink=130+Math.floor(Math.random()*120)}
    if(blink>0){
      blink--;const lid=Math.sin((blink/6)*Math.PI)*10;
      ctx.fillStyle="rgba(16,18,24,0.88)";
      ctx.beginPath();ctx.ellipse(138,144,21,lid,0,0,Math.PI*2);ctx.fill();
      ctx.beginPath();ctx.ellipse(222,144,21,lid,0,0,Math.PI*2);ctx.fill();
    }
  }
  requestAnimationFrame(animateAvatar);
}
animateAvatar();
</script></body></html>"""
