AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Living 3D Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#06070b;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:336px;background:rgba(12,14,20,.96);border:1.5px solid rgba(255,208,80,.72);border-radius:30px;padding:14px;box-shadow:0 0 55px rgba(255,193,7,.28),0 24px 60px rgba(0,0,0,.9);transition:all .28s ease;position:relative}
.pod.listening{border-color:#ffe57f;box-shadow:0 0 58px rgba(255,215,64,.52)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 72px rgba(255,193,7,.75)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:#07080c;perspective:700px}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block;transition:transform .12s ease-out}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 4px 6px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#e0b841}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12.5px;color:#f5edd6;max-height:58px;overflow-y:auto;margin-bottom:9px;line-height:1.4;padding:0 2px}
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
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">3D RADIANT STANDBY</span></span><span>AUREN 3D</span></div>
  <div id="reply" class="reply">Tap Mic or type below to converse with Auren.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Converse with Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
const portrait=new Image();portrait.src="/avatar";
let speaking=false,listening=false,thinking=false,syllablePulse=0,blink=0,nextBlink=115,t=0,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0;

function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING":listening?"LISTENING":thinking?"THINKING...":"3D RADIANT STANDBY";
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*16;targetPitch=((e.clientY-r.top)/r.height-0.5)*-14});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});

function speakWeb(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const vs=window.speechSynthesis.getVoices();
  const male=vs.find(v=>/male|daniel|david|alex|google uk english male/i.test(v.name));
  if(male)u.voice=male;
  u.rate=0.97;u.pitch=0.84;
  u.onstart=()=>{speaking=true;thinking=false;syncState()};
  u.onboundary=()=>{syllablePulse=1.0};
  u.onend=u.onerror=()=>{speaking=false;syllablePulse=0;syncState()};
  window.speechSynthesis.speak(u);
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
    const answer=d.reply||"I am listening.";
    rep.textContent=answer;thinking=false;speakWeb(answer);
  }catch(err){thinking=false;syncState();rep.textContent="Offline local reply: "+text}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Use Chrome/Safari for voice mic.";return}
  if(listening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{listening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{listening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function animateAvatar(){
  t+=0.05;syllablePulse*=0.84;
  const wave=speaking?Math.max(syllablePulse,0.35+0.65*Math.abs(Math.sin(t*5.4)*Math.cos(t*3.2))):(listening?0.24:0.06);
  const autoY=speaking?Math.sin(t*1.1)*5.5:Math.sin(t*0.4)*3;
  const autoX=speaking?Math.sin(t*2.1)*3.5:(listening?3:Math.cos(t*0.45)*2);
  curYaw+=(targetYaw+autoY-curYaw)*0.12;
  curPitch+=(targetPitch+autoX-curPitch)*0.12;
  curJaw+=(wave*11-curJaw)*0.34;
  cv.style.transform=`rotateY(${curYaw.toFixed(2)}deg) rotateX(${curPitch.toFixed(2)}deg) scale(${(1.03+wave*0.02).toFixed(3)})`;

  ctx.clearRect(0,0,360,360);
  if(portrait.complete&&portrait.naturalWidth>0){
    ctx.drawImage(portrait,0,0,360,360);
    if(curJaw>0.4){
      ctx.save();
      ctx.beginPath();ctx.ellipse(180,238,54,44,0,0,Math.PI);ctx.clip();
      ctx.fillStyle="#08090d";ctx.fillRect(126,204,108,16+curJaw);
      ctx.drawImage(portrait,0,curJaw,360,360);
      ctx.restore();
      ctx.fillStyle="rgba(255,215,85,"+(0.45+wave*0.45)+")";
      ctx.beginPath();ctx.ellipse(180,213+curJaw*0.35,22+wave*6,1.5+curJaw*0.38,0,0,Math.PI*2);ctx.fill();
    }
    ctx.save();ctx.globalCompositeOperation="screen";
    [[138,144],[222,144]].forEach(([ex,ey])=>{
      const g=ctx.createRadialGradient(ex,ey,1,ex,ey,22+wave*14);
      g.addColorStop(0,"rgba(255,248,210,"+(0.45+wave*0.5)+")");
      g.addColorStop(0.45,"rgba(255,193,7,"+(0.25+wave*0.35)+")");
      g.addColorStop(1,"rgba(255,179,0,0)");
      ctx.fillStyle=g;ctx.beginPath();ctx.arc(ex,ey,22+wave*14,0,Math.PI*2);ctx.fill();
    });
    const aura=ctx.createRadialGradient(180,165,95,180,165,185);
    aura.addColorStop(0,"rgba(255,213,79,0)");
    aura.addColorStop(0.6,"rgba(255,200,55,"+(0.12+wave*0.28)+")");
    aura.addColorStop(1,"rgba(255,175,20,0)");
    ctx.fillStyle=aura;ctx.fillRect(0,0,360,360);
    ctx.restore();
    if(--nextBlink<=0){blink=5;nextBlink=115+Math.floor(Math.random()*110)}
    if(blink>0){
      blink--;ctx.fillStyle="rgba(16,18,24,0.88)";
      ctx.beginPath();ctx.ellipse(138,144,21,11,0,0,Math.PI*2);ctx.fill();
      ctx.beginPath();ctx.ellipse(222,144,21,11,0,0,Math.PI*2);ctx.fill();
    }
  }
  requestAnimationFrame(animateAvatar);
}
animateAvatar();
</script></body></html>"""
