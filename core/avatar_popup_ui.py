AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Mystical Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#07080c;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:324px;background:rgba(13,15,22,.96);border:1.5px solid rgba(255,204,77,.7);border-radius:28px;padding:14px;box-shadow:0 0 45px rgba(255,191,54,.22),0 20px 50px rgba(0,0,0,.85);transition:all .25s ease;position:relative}
.pod.listening{border-color:#ffe082;box-shadow:0 0 48px rgba(255,213,79,.45)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 58px rgba(255,193,7,.65)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:20px;overflow:hidden;background:radial-gradient(circle at 50% 48%,#292010 0%,#0b0d14 68%,#06070a 100%)}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 2px 6px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#d4af37}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12px;color:#f1e8cf;max-height:50px;overflow-y:auto;margin-bottom:8px;line-height:1.35}
.controls{display:flex;gap:6px}
input{flex:1;min-width:0;background:#0a0c11;border:1px solid #3d331c;border-radius:10px;padding:9px 10px;color:#fff8e1;font-size:12px;outline:none}
button{background:linear-gradient(135deg,#ffd54f,#d49b27);color:#12100b;border:none;border-radius:10px;padding:9px 11px;font-weight:800;font-size:12px;cursor:pointer}
button.mic{background:#242016;color:#ffd54f;border:1px solid #4a3c1b}
button.mic.on{background:#ffd54f;color:#12100b}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(18,16,11,.85);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="320" height="320"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">RADIANT STANDBY</span></span><span>AUREN v5.3</span></div>
  <div id="reply" class="reply">Tap Mic or speak your query below.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Speak to Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
let localSpeaking=false,localListening=false,blink=0,nextBlink=120,t=0,audioUnlocked=false;
function syncState(){pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(localSpeaking?" speaking":localListening?" listening":"");st.textContent=localSpeaking?"SPEAKING":localListening?"LISTENING":"RADIANT STANDBY"}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
function speakWeb(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const vs=window.speechSynthesis.getVoices();
  const male=vs.find(v=>/male|daniel|david|alex|google uk english male/i.test(v.name));
  if(male)u.voice=male;
  u.rate=0.98;u.pitch=0.86;
  u.onstart=()=>{localSpeaking=true;syncState()};
  u.onend=u.onerror=()=>{localSpeaking=false;syncState()};
  window.speechSynthesis.speak(u);
}
async function sendPrompt(overrideText){
  unlockAudio();
  const inp=document.getElementById("q"),text=String(overrideText||inp.value||"").trim();
  if(!text)return;
  if(!overrideText)inp.value="";
  st.textContent="CHANNELING...";
  try{
    const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text})});
    const d=await r.json();
    const answer=d.reply||JSON.stringify(d);
    rep.textContent=answer;
    speakWeb(answer);
  }catch(err){rep.textContent="Connection error: "+(err.message||err);st.textContent="RADIANT STANDBY"}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Voice mic requires Chrome/Safari.";return}
  if(localListening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{localListening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{localListening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function drawFace(){
  t+=0.05;ctx.clearRect(0,0,320,320);
  const energy=localSpeaking?(0.5+0.5*Math.abs(Math.sin(t*4.4)*Math.cos(t*2.8))):(localListening?0.28:0.1);
  const swayX=Math.sin(t*0.45)*3,swayY=Math.cos(t*0.6)*2.5;
  ctx.save();ctx.translate(160+swayX,162+swayY);

  // 1. Radiant Golden Rays & Mystical Sunburst Aura
  const rayCount=24;
  for(let i=0;i<rayCount;i++){
    const ang=(i/rayCount)*Math.PI*2+t*0.18;
    const len=132+Math.sin(t*2+i)*12+energy*24;
    const g=ctx.createLinearGradient(0,0,Math.cos(ang)*len,Math.sin(ang)*len);
    g.addColorStop(0,"rgba(255,215,85,"+(0.22+energy*0.35)+")");
    g.addColorStop(1,"rgba(255,180,30,0)");
    ctx.strokeStyle=g;ctx.lineWidth=(i%2===0?3.2:1.4)+energy*2;
    ctx.beginPath();ctx.moveTo(Math.cos(ang)*42,Math.sin(ang)*42);ctx.lineTo(Math.cos(ang)*len,Math.sin(ang)*len);ctx.stroke();
  }
  // Sacred geometric golden aura rings
  ctx.strokeStyle="rgba(255,213,79,"+(0.35+energy*0.45)+")";ctx.lineWidth=1.8+energy*2.5;
  ctx.beginPath();ctx.arc(0,0,126+energy*6,0,Math.PI*2);ctx.stroke();
  ctx.strokeStyle="rgba(255,193,7,0.24)";ctx.lineWidth=1;
  ctx.beginPath();ctx.arc(0,0,138-energy*4,0,Math.PI*2);ctx.stroke();

  // 2. Sculpted Obsidian-Gold Robotic Head & Crown Crest
  const armor=ctx.createLinearGradient(0,-106,0,112);
  armor.addColorStop(0,"#241f18");armor.addColorStop(0.55,"#13141c");armor.addColorStop(1,"#090a0f");
  ctx.fillStyle=armor;ctx.strokeStyle="#e6b83a";ctx.lineWidth=2.2;
  ctx.beginPath();
  ctx.moveTo(0,-106);
  ctx.lineTo(44,-94);ctx.lineTo(76,-52);ctx.lineTo(74,10);
  ctx.lineTo(48,74);ctx.lineTo(0,104);
  ctx.lineTo(-48,74);ctx.lineTo(-74,10);
  ctx.lineTo(-76,-52);ctx.lineTo(-44,-94);ctx.closePath();
  ctx.fill();ctx.stroke();

  // Mystical forehead third-eye filigree & robotic panel seams
  ctx.strokeStyle="rgba(255,213,79,0.45)";ctx.lineWidth=1.3;
  ctx.beginPath();ctx.moveTo(0,-94);ctx.lineTo(0,-58);ctx.stroke();
  ctx.beginPath();ctx.moveTo(-64,-18);ctx.lineTo(-44,24);ctx.lineTo(-24,62);ctx.stroke();
  ctx.beginPath();ctx.moveTo(64,-18);ctx.lineTo(44,24);ctx.lineTo(24,62);ctx.stroke();
  ctx.fillStyle="#ffd54f";ctx.beginPath();ctx.moveTo(0,-66);ctx.lineTo(6,-56);ctx.lineTo(0,-46);ctx.lineTo(-6,-56);ctx.closePath();ctx.fill();

  // Angular robotic brow plates
  const browShift=localSpeaking?-2.5-energy*2.5:(localListening?-3:0);
  ctx.strokeStyle="#ffd54f";ctx.lineWidth=3;
  ctx.beginPath();ctx.moveTo(-54,-30+browShift);ctx.lineTo(-16,-24+browShift);ctx.stroke();
  ctx.beginPath();ctx.moveTo(54,-30+browShift);ctx.lineTo(16,-24+browShift);ctx.stroke();

  // 3. Luminous Gold Glowing Orb Eyes
  if(--nextBlink<=0){blink=5;nextBlink=125+Math.floor(Math.random()*110)}
  const eyeScaleY=blink>0?0.12:1;if(blink>0)blink--;
  [-33,33].forEach(ex=>{
    ctx.save();ctx.translate(ex,-10);ctx.scale(1,eyeScaleY);
    // Dark recessed ocular socket
    ctx.fillStyle="#06070a";ctx.beginPath();ctx.arc(0,0,16,0,Math.PI*2);ctx.fill();
    // Radiant golden orb glow
    const orb=ctx.createRadialGradient(0,0,1,0,0,15+energy*4);
    orb.addColorStop(0,"#ffffff");
    orb.addColorStop(0.32,"#ffe57f");
    orb.addColorStop(0.7,"#ffb300");
    orb.addColorStop(1,"rgba(255,179,0,0)");
    ctx.fillStyle=orb;ctx.shadowColor="#ffd54f";ctx.shadowBlur=18+energy*12;
    ctx.beginPath();ctx.arc(Math.sin(t*0.35)*1.5,0,14+energy*2,0,Math.PI*2);ctx.fill();
    ctx.shadowBlur=0;ctx.restore();
  });

  // Robotic nasal ridge
  ctx.strokeStyle="rgba(230,184,58,0.5)";ctx.lineWidth=1.6;
  ctx.beginPath();ctx.moveTo(-6,-6);ctx.lineTo(-4,24);ctx.lineTo(0,28);ctx.lineTo(4,24);ctx.lineTo(6,-6);ctx.stroke();

  // 4. Articulated Robotic Vocal Aperture (Golden Harmonic Mouth)
  const mouthH=localSpeaking?(3+energy*14):1.5;
  const mouthW=26+energy*6;
  ctx.fillStyle="#07080c";ctx.strokeStyle="#ffd54f";ctx.lineWidth=2;
  ctx.beginPath();
  ctx.moveTo(-mouthW,54);ctx.lineTo(-mouthW*0.6,54-mouthH);ctx.lineTo(mouthW*0.6,54-mouthH);
  ctx.lineTo(mouthW,54);ctx.lineTo(mouthW*0.6,54+mouthH);ctx.lineTo(-mouthW*0.6,54+mouthH);ctx.closePath();
  ctx.fill();ctx.stroke();
  if(localSpeaking){
cd ~/a1b2c3

cat << 'EOF' > core/avatar_popup_ui.py
AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Mystical Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#07080c;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:324px;background:rgba(13,15,22,.96);border:1.5px solid rgba(255,204,77,.7);border-radius:28px;padding:14px;box-shadow:0 0 45px rgba(255,191,54,.22),0 20px 50px rgba(0,0,0,.85);transition:all .25s ease;position:relative}
.pod.listening{border-color:#ffe082;box-shadow:0 0 48px rgba(255,213,79,.45)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 58px rgba(255,193,7,.65)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:20px;overflow:hidden;background:radial-gradient(circle at 50% 48%,#292010 0%,#0b0d14 68%,#06070a 100%)}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 2px 6px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#d4af37}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12px;color:#f1e8cf;max-height:50px;overflow-y:auto;margin-bottom:8px;line-height:1.35}
.controls{display:flex;gap:6px}
input{flex:1;min-width:0;background:#0a0c11;border:1px solid #3d331c;border-radius:10px;padding:9px 10px;color:#fff8e1;font-size:12px;outline:none}
button{background:linear-gradient(135deg,#ffd54f,#d49b27);color:#12100b;border:none;border-radius:10px;padding:9px 11px;font-weight:800;font-size:12px;cursor:pointer}
button.mic{background:#242016;color:#ffd54f;border:1px solid #4a3c1b}
button.mic.on{background:#ffd54f;color:#12100b}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(18,16,11,.85);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="320" height="320"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">RADIANT STANDBY</span></span><span>AUREN v5.3</span></div>
  <div id="reply" class="reply">Tap Mic or speak your query below.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Speak to Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
let localSpeaking=false,localListening=false,blink=0,nextBlink=120,t=0,audioUnlocked=false;
function syncState(){pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(localSpeaking?" speaking":localListening?" listening":"");st.textContent=localSpeaking?"SPEAKING":localListening?"LISTENING":"RADIANT STANDBY"}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
function speakWeb(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const vs=window.speechSynthesis.getVoices();
  const male=vs.find(v=>/male|daniel|david|alex|google uk english male/i.test(v.name));
  if(male)u.voice=male;
  u.rate=0.98;u.pitch=0.86;
  u.onstart=()=>{localSpeaking=true;syncState()};
  u.onend=u.onerror=()=>{localSpeaking=false;syncState()};
  window.speechSynthesis.speak(u);
}
async function sendPrompt(overrideText){
  unlockAudio();
  const inp=document.getElementById("q"),text=String(overrideText||inp.value||"").trim();
  if(!text)return;
  if(!overrideText)inp.value="";
  st.textContent="CHANNELING...";
  try{
    const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text})});
    const d=await r.json();
    const answer=d.reply||JSON.stringify(d);
    rep.textContent=answer;
    speakWeb(answer);
  }catch(err){rep.textContent="Connection error: "+(err.message||err);st.textContent="RADIANT STANDBY"}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Voice mic requires Chrome/Safari.";return}
  if(localListening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{localListening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results.transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{localListening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function drawFace(){
  t+=0.05;ctx.clearRect(0,0,320,320);
  const energy=localSpeaking?(0.5+0.5*Math.abs(Math.sin(t*4.4)*Math.cos(t*2.8))):(localListening?0.28:0.1);
  const swayX=Math.sin(t*0.45)*3,swayY=Math.cos(t*0.6)*2.5;
  ctx.save();ctx.translate(160+swayX,162+swayY);

  for(let i=0;i<24;i++){
    const ang=(i/24)*Math.PI*2+t*0.18;
    const len=132+Math.sin(t*2+i)*12+energy*24;
    const g=ctx.createLinearGradient(0,0,Math.cos(ang)*len,Math.sin(ang)*len);
    g.addColorStop(0,"rgba(255,215,85,"+(0.22+energy*0.35)+")");
    g.addColorStop(1,"rgba(255,180,30,0)");
    ctx.strokeStyle=g;ctx.lineWidth=(i%2===0?3.2:1.4)+energy*2;
    ctx.beginPath();ctx.moveTo(Math.cos(ang)*42,Math.sin(ang)*42);ctx.lineTo(Math.cos(ang)*len,Math.sin(ang)*len);ctx.stroke();
  }
  ctx.strokeStyle="rgba(255,213,79,"+(0.35+energy*0.45)+")";ctx.lineWidth=1.8+energy*2.5;
  ctx.beginPath();ctx.arc(0,0,126+energy*6,0,Math.PI*2);ctx.stroke();
  ctx.strokeStyle="rgba(255,193,7,0.24)";ctx.lineWidth=1;
  ctx.beginPath();ctx.arc(0,0,138-energy*4,0,Math.PI*2);ctx.stroke();

  const armor=ctx.createLinearGradient(0,-106,0,112);
  armor.addColorStop(0,"#241f18");armor.addColorStop(0.55,"#13141c");armor.addColorStop(1,"#090a0f");
  ctx.fillStyle=armor;ctx.strokeStyle="#e6b83a";ctx.lineWidth=2.2;
  ctx.beginPath();
  ctx.moveTo(0,-106);ctx.lineTo(44,-94);ctx.lineTo(76,-52);ctx.lineTo(74,10);
  ctx.lineTo(48,74);ctx.lineTo(0,104);ctx.lineTo(-48,74);ctx.lineTo(-74,10);
  ctx.lineTo(-76,-52);ctx.lineTo(-44,-94);ctx.closePath();ctx.fill();ctx.stroke();

  ctx.strokeStyle="rgba(255,213,79,0.45)";ctx.lineWidth=1.3;
  ctx.beginPath();ctx.moveTo(0,-94);ctx.lineTo(0,-58);ctx.stroke();
  ctx.beginPath();ctx.moveTo(-64,-18);ctx.lineTo(-44,24);ctx.lineTo(-24,62);ctx.stroke();
  ctx.beginPath();ctx.moveTo(64,-18);ctx.lineTo(44,24);ctx.lineTo(24,62);ctx.stroke();
  ctx.fillStyle="#ffd54f";ctx.beginPath();ctx.moveTo(0,-66);ctx.lineTo(6,-56);ctx.lineTo(0,-46);ctx.lineTo(-6,-56);ctx.closePath();ctx.fill();

  const browShift=localSpeaking?-2.5-energy*2.5:(localListening?-3:0);
  ctx.strokeStyle="#ffd54f";ctx.lineWidth=3;
  ctx.beginPath();ctx.moveTo(-54,-30+browShift);ctx.lineTo(-16,-24+browShift);ctx.stroke();
  ctx.beginPath();ctx.moveTo(54,-30+browShift);ctx.lineTo(16,-24+browShift);ctx.stroke();

  if(--nextBlink<=0){blink=5;nextBlink=125+Math.floor(Math.random()*110)}
  const eyeScaleY=blink>0?0.12:1;if(blink>0)blink--;
  [-33,33].forEach(ex=>{
    ctx.save();ctx.translate(ex,-10);ctx.scale(1,eyeScaleY);
    ctx.fillStyle="#06070a";ctx.beginPath();ctx.arc(0,0,16,0,Math.PI*2);ctx.fill();
    const orb=ctx.createRadialGradient(0,0,1,0,0,15+energy*4);
    orb.addColorStop(0,"#ffffff");orb.addColorStop(0.32,"#ffe57f");orb.addColorStop(0.7,"#ffb300");orb.addColorStop(1,"rgba(255,179,0,0)");
    ctx.fillStyle=orb;ctx.shadowColor="#ffd54f";ctx.shadowBlur=18+energy*12;
    ctx.beginPath();ctx.arc(Math.sin(t*0.35)*1.5,0,14+energy*2,0,Math.PI*2);ctx.fill();
    ctx.shadowBlur=0;ctx.restore();
  });

  ctx.strokeStyle="rgba(230,184,58,0.5)";ctx.lineWidth=1.6;
  ctx.beginPath();ctx.moveTo(-6,-6);ctx.lineTo(-4,24);ctx.lineTo(0,28);ctx.lineTo(4,24);ctx.lineTo(6,-6);ctx.stroke();

  const mouthH=localSpeaking?(3+energy*14):1.5,mouthW=26+energy*6;
  ctx.fillStyle="#07080c";ctx.strokeStyle="#ffd54f";ctx.lineWidth=2;
  ctx.beginPath();ctx.moveTo(-mouthW,54);ctx.lineTo(-mouthW*0.6,54-mouthH);ctx.lineTo(mouthW*0.6,54-mouthH);
  ctx.lineTo(mouthW,54);ctx.lineTo(mouthW*0.6,54+mouthH);ctx.lineTo(-mouthW*0.6,54+mouthH);ctx.closePath();ctx.fill();ctx.stroke();
  if(localSpeaking){ctx.fillStyle="#ffe57f";ctx.shadowColor="#ffd54f";ctx.shadowBlur=10;ctx.fillRect(-mouthW*0.7,53,mouthW*1.4,2.5);ctx.shadowBlur=0}

  ctx.restore();requestAnimationFrame(drawFace);
}
drawFace();
</script></body></html>"""
