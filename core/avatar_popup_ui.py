AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren 3D Virtual Robot</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#06070b;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:336px;background:rgba(12,14,20,.96);border:1.5px solid rgba(255,208,80,.72);border-radius:30px;padding:14px;box-shadow:0 0 55px rgba(255,193,7,.24),0 24px 60px rgba(0,0,0,.9);transition:all .28s ease;position:relative}
.pod.listening{border-color:#ffe57f;box-shadow:0 0 55px rgba(255,215,64,.48)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 68px rgba(255,193,7,.7)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:radial-gradient(circle at 50% 45%,#2c210e 0%,#0b0d14 68%,#050609 100%)}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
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
let speaking=false,listening=false,thinking=false,syllablePulse=0,blink=0,nextBlink=110,t=0,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0,curBrow=0;

function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING":listening?"LISTENING":thinking?"THINKING...":"3D RADIANT STANDBY";
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}

cv.addEventListener("pointermove",(e)=>{
  const r=cv.getBoundingClientRect();
  targetYaw=((e.clientX-r.left)/r.width-0.5)*0.55;
  targetPitch=((e.clientY-r.top)/r.height-0.5)*0.4;
});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});

function speakWeb(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const vs=window.speechSynthesis.getVoices();
  const male=vs.find(v=>/male|daniel|david|alex|google uk english male/i.test(v.name));
  if(male)u.voice=male;
  u.rate=0.97;u.pitch=0.85;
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
    rep.textContent=answer;
    thinking=false;
    speakWeb(answer);
  }catch(err){
    thinking=false;syncState();
    rep.textContent="Offline local reply: "+text;
  }
}

const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Use Chrome/Safari for native voice mic.";return}
  if(listening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{listening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{listening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function proj(x,y,z,yaw,pitch){
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const x1=x*cy-z*sy, z1=x*sy+z*cy;
  const y2=y*cp-z1*sp, z2=y*sp+z1*cp;
  const f=340/(340+z2);
  return {x:180+x1*f,y:182+y2*f,z:z2,s:f};
}
function poly(pts,yaw,pitch,fill,stroke,lw){
  const p=pts.map(v=>proj(v[0],v[1],v[2],yaw,pitch));
  ctx.beginPath();ctx.moveTo(p[0].x,p[0].y);
  for(let i=1;i<p.length;i++)ctx.lineTo(p[i].x,p[i].y);
  ctx.closePath();
  if(fill){ctx.fillStyle=fill;ctx.fill()}
  if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=lw||1.5;ctx.stroke()}
  return p;
}
function draw3DRobot(){
  t+=0.05;ctx.clearRect(0,0,360,360);
  syllablePulse*=0.84;
  const wave=speaking?Math.max(syllablePulse,0.35+0.65*Math.abs(Math.sin(t*5.2)*Math.cos(t*3.1))):(listening?0.22:0.06);
  const autoYaw=speaking?Math.sin(t*0.9)*0.14:(thinking?0.18:Math.sin(t*0.35)*0.07);
  const autoPitch=speaking?Math.sin(t*1.8)*0.07-0.03:(listening?-0.06:(thinking?-0.1:Math.cos(t*0.4)*0.04));
  curYaw+=(targetYaw+autoYaw-curYaw)*0.12;
  curPitch+=(targetPitch+autoPitch-curPitch)*0.12;
  curJaw+=(wave*16-curJaw)*0.32;
  const goalBrow=thinking?-6:(speaking?-3-wave*3:(listening?-4:0));
  curBrow+=(goalBrow-curBrow)*0.15;

  // 1. 3D Volumetric Golden Rays & Halo behind head
  ctx.save();ctx.translate(180,180);
  for(let i=0;i<28;i++){
    const a=(i/28)*Math.PI*2+t*0.16,len=148+Math.sin(t*2.2+i)*14+wave*26;
    const g=ctx.createLinearGradient(0,0,Math.cos(a)*len,Math.sin(a)*len);
    g.addColorStop(0,"rgba(255,218,90,"+(0.25+wave*0.38)+")");g.addColorStop(1,"rgba(255,175,20,0)");
    ctx.strokeStyle=g;ctx.lineWidth=(i%2===0?3.4:1.4)+wave*2;
    ctx.beginPath();ctx.moveTo(Math.cos(a)*36,Math.sin(a)*36);ctx.lineTo(Math.cos(a)*len,Math.sin(a)*len);ctx.stroke();
  }
  ctx.restore();
  // Tilted 3D Orbital Golden Ring
  ctx.strokeStyle="rgba(255,213,79,"+(0.42+wave*0.45)+")";ctx.lineWidth=2.2;
  ctx.beginPath();
  for(let i=0;i<=48;i++){
    const a=(i/48)*Math.PI*2,p=proj(Math.cos(a)*142,Math.sin(a)*28,Math.sin(a)*142,curYaw*0.6,curPitch*0.6+0.25);
    if(i===0)ctx.moveTo(p.x,p.y);else ctx.lineTo(p.x,p.y);
  }
  ctx.stroke();

  // 2. 3D Sculpted Obsidian & Gold Cranial Facets (depth-shaded)
  const shadeL=curYaw>0?"#1a1712":"#2b2419",shadeR=curYaw<0?"#1a1712":"#2b2419";
  // Side temples (3D depth)
  poly([[-52,-88,18],[-86,-44,-18],[-82,22,-16],[-56,64,8],[-54,-24,38]],curYaw,curPitch,shadeL,"#c99b2e",1.6);
  poly([[52,-88,18],[86,-44,-18],[82,22,-16],[56,64,8],[54,-24,38]],curYaw,curPitch,shadeR,"#c99b2e",1.6);
  // Forehead & Crown Crest
  poly([[0,-116,24],[52,-88,18],[54,-24,38],[0,-34,54],[-54,-24,38],[-52,-88,18]],curYaw,curPitch,"#231f18","#ffd54f",2);
  // Mystical Third-Eye Golden Diamond
  poly([[0,-82,48],[9,-68,51],[0,-54,53],[-9,-68,51]],curYaw,curPitch,"#ffd54f","#fff8e1",1);
  // Upper Cheekbones & Nose Bridge
  poly([[-54,-24,38],[-16,-26,52],[-12,24,58],[-48,46,32]],curYaw,curPitch,"#171922","#d4af37",1.5);
  poly([[54,-24,38],[16,-26,52],[12,24,58],[48,46,32]],curYaw,curPitch,"#13151d","#d4af37",1.5);
  poly([[-16,-26,52],[0,-34,54],[16,-26,52],[10,28,64],[0,34,68],[-10,28,64]],curYaw,curPitch,"#2b251b","#ffd54f",1.6);

  // 3. Articulated 3D Lower Mandible / Jaw (moves down & forward with speech!)
  const jY=curJaw,jZ=curJaw*0.35;
  poly([[-48,46,32],[-14,42+jY*0.4,56+jZ],[14,42+jY*0.4,56+jZ],[48,46,32],[36,92+jY,26+jZ],[0,114+jY,38+jZ],[-36,92+jY,26+jZ]],curYaw,curPitch,"#1c1914","#ffd54f",2.1);
  // Glowing Golden Vocal Core inside mouth cavity
  if(curJaw>1.2){
    poly([[-22,42,52],[22,42,52],[18,44+jY*0.85,54],[-18,44+jY*0.85,54]],curYaw,curPitch,"#ffd54f","#ffffff",1);
  }

  // 4. Expressive 3D Brow Plates
  poly([[-56,-34+curBrow,40],[-16,-28+curBrow,55],[-18,-21+curBrow,55],[-54,-27+curBrow,40]],curYaw,curPitch,"#ffd54f");
  poly([[56,-34+curBrow,40],[16,-28+curBrow,55],[18,-21+curBrow,55],[54,-27+curBrow,40]],curYaw,curPitch,"#ffd54f");

  // 5. 3D Luminous Gold Orb Eyes
  if(--nextBlink<=0){blink=5;nextBlink=115+Math.floor(Math.random()*110)}
  const eyeScale=blink>0?0.12:1;if(blink>0)blink--;
  [-34,34].forEach(ex=>{
    const ep=proj(ex,-12,48,curYaw,curPitch);
    const r=15*ep.s;
    ctx.save();ctx.translate(ep.x,ep.y);ctx.scale(1,eyeScale);
    ctx.fillStyle="#050609";ctx.beginPath();ctx.arc(0,0,r*1.12,0,Math.PI*2);ctx.fill();
    const orb=ctx.createRadialGradient(curYaw*6,curPitch*6,1,0,0,r*(1.1+wave*0.25));
    orb.addColorStop(0,"#ffffff");orb.addColorStop(0.32,"#ffe57f");orb.addColorStop(0.72,"#ffb300");orb.addColorStop(1,"rgba(255,179,0,0)");
    ctx.fillStyle=orb;ctx.shadowColor="#ffd54f";ctx.shadowBlur=18+wave*14;
    ctx.beginPath();ctx.arc(curYaw*4,curPitch*4,r,0,Math.PI*2);ctx.fill();ctx.restore();
  });

  requestAnimationFrame(draw3DRobot);
}
draw3DRobot();
</script></body></html>"""
