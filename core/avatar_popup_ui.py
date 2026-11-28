AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Living Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#090b10;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:320px;background:rgba(16,19,27,.96);border:1.5px solid rgba(245,185,66,.6);border-radius:28px;padding:14px;box-shadow:0 20px 50px rgba(0,0,0,.8);transition:all .25s ease;position:relative}
.pod.listening{border-color:#34a853;box-shadow:0 0 32px rgba(52,168,83,.5)}
.pod.speaking{border-color:#f5b942;box-shadow:0 0 38px rgba(245,185,66,.6)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:20px;overflow:hidden;background:radial-gradient(circle at 50% 42%,#1a2336 0%,#090b10 75%)}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 2px 6px;font-size:11px;font-weight:700;letter-spacing:.06em;color:#9aa0a6}
.dot{width:8px;height:8px;border-radius:50%;background:#5f6368;display:inline-block;margin-right:6px}
.listening .dot{background:#34a853;box-shadow:0 0 8px #34a853}
.speaking .dot{background:#f5b942;box-shadow:0 0 8px #f5b942}
.reply{font-size:12px;color:#e2e8f0;max-height:48px;overflow-y:auto;margin-bottom:8px;line-height:1.35}
.controls{display:flex;gap:6px}
input{flex:1;min-width:0;background:#0d0f14;border:1px solid #2e323c;border-radius:10px;padding:9px 10px;color:#fff;font-size:12px;outline:none}
button{background:#f5b942;color:#121316;border:none;border-radius:10px;padding:9px 11px;font-weight:700;font-size:12px;cursor:pointer}
button.mic{background:#2e323c;color:#e8eaed}
button.mic.on{background:#34a853;color:#fff}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(18,19,22,.8);color:#e8eaed;border:1px solid #3c4043;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="320" height="320"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">STANDBY</span></span><span>AUREN v5.3</span></div>
  <div id="reply" class="reply">Tap Mic or type below to talk with Auren.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Ask Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
let localSpeaking=false,localListening=false,blink=0,nextBlink=110,t=0,audioUnlocked=false;
function syncState(){pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(localSpeaking?" speaking":localListening?" listening":"");st.textContent=localSpeaking?"SPEAKING":localListening?"LISTENING":"STANDBY"}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
function speakWeb(text){
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const vs=window.speechSynthesis.getVoices();
  const male=vs.find(v=>/male|daniel|david|alex|google uk english male|en-us/i.test(v.name));
  if(male)u.voice=male;
  u.rate=1.0;u.pitch=0.88;
  u.onstart=()=>{localSpeaking=true;syncState()};
  u.onend=u.onerror=()=>{localSpeaking=false;syncState()};
  window.speechSynthesis.speak(u);
}
async function sendPrompt(overrideText){
  unlockAudio();
  const inp=document.getElementById("q"),text=(overrideText||inp.value).trim();
  if(!text)return;
  if(!overrideText)inp.value="";
  st.textContent="THINKING...";
  try{
    const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text})});
    const d=await r.json();
    const answer=d.reply||JSON.stringify(d);
    rep.textContent=answer;
    speakWeb(answer);
  }catch(err){rep.textContent="Error: "+err;st.textContent="STANDBY"}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Speech input unsupported in this browser; type below.";return}
  if(localListening&&recog){recog.stop();return}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  recog.onstart=()=>{localListening=true;document.getElementById("micBtn").classList.add("on");syncState()};
  recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{localListening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
function drawFace(){
  t+=0.06;ctx.clearRect(0,0,320,320);
  const energy=localSpeaking?(0.45+0.55*Math.abs(Math.sin(t*4.5)*Math.cos(t*2.9))):(localListening?0.25:0.06);
  const accent=localSpeaking?"#f5b942":localListening?"#34a853":"#56ccf2";
  const swayX=Math.sin(t*0.5)*3.5,swayY=Math.cos(t*0.65)*3;
  ctx.save();ctx.translate(160+swayX,162+swayY);
  // Outer holographic aura rings
  ctx.strokeStyle=accent;ctx.globalAlpha=0.28+energy*0.4;ctx.lineWidth=2+energy*4;
  ctx.beginPath();ctx.arc(0,0,136+energy*10,0,Math.PI*2);ctx.stroke();
  ctx.globalAlpha=0.16;ctx.lineWidth=1.5;
  ctx.beginPath();ctx.arc(0,0,120-energy*4,0,Math.PI*2);ctx.stroke();
  ctx.globalAlpha=1;
  // Sculpted cybernetic head & jaw
  const grad=ctx.createLinearGradient(0,-105,0,115);
  grad.addColorStop(0,"#243047");grad.addColorStop(0.6,"#161d2b");grad.addColorStop(1,"#0e131d");
  ctx.fillStyle=grad;ctx.strokeStyle=accent;ctx.lineWidth=2;
  ctx.beginPath();
  ctx.moveTo(0,-104);
  ctx.bezierCurveTo(64,-104,84,-55,78,6);
  ctx.bezierCurveTo(74,48,46,88,0,104);
  ctx.bezierCurveTo(-46,88,-74,48,-78,6);
  ctx.bezierCurveTo(-84,-55,-64,-104,0,-104);
  ctx.fill();ctx.stroke();
  // Cheek & temple cybernetic circuit lines
  ctx.strokeStyle="rgba(86,204,242,0.28)";ctx.lineWidth=1.2;
  ctx.beginPath();ctx.moveTo(-66,-12);ctx.lineTo(-48,22);ctx.lineTo(-32,54);ctx.stroke();
  ctx.beginPath();ctx.moveTo(66,-12);ctx.lineTo(48,22);ctx.lineTo(32,54);ctx.stroke();
  // Eyebrows
  const browLift=localSpeaking?-3-energy*3:(localListening?-4:0);
  ctx.strokeStyle=accent;ctx.lineWidth=3.2;ctx.lineCap="round";
  ctx.beginPath();ctx.moveTo(-52,-32+browLift);ctx.quadraticCurveTo(-32,-38+browLift,-14,-31+browLift);ctx.stroke();
  ctx.beginPath();ctx.moveTo(14,-31+browLift);ctx.quadraticCurveTo(32,-38+browLift,52,-32+browLift);ctx.stroke();
  // Eyes with blinking
  if(--nextBlink<=0){blink=6;nextBlink=115+Math.floor(Math.random()*110)}
  const eyeH=blink>0?1.5:11;if(blink>0)blink--;
  [-33,33].forEach(ex=>{
    ctx.fillStyle="#070a10";ctx.beginPath();ctx.ellipse(ex,-14,17,eyeH,0,0,Math.PI*2);ctx.fill();
    if(eyeH>3){
      ctx.fillStyle=accent;ctx.shadowColor=accent;ctx.shadowBlur=12;
      ctx.beginPath();ctx.arc(ex+Math.sin(t*0.4)*2,-14,6.5,0,Math.PI*2);ctx.fill();
      ctx.shadowBlur=0;ctx.fillStyle="#ffffff";
      ctx.beginPath();ctx.arc(ex-2,-16,2,0,Math.PI*2);ctx.fill();
    }
  });
  // Nose bridge
  ctx.strokeStyle="rgba(148,163,184,0.45)";ctx.lineWidth=1.8;
  ctx.beginPath();ctx.moveTo(0,-10);ctx.lineTo(-4,24);ctx.lineTo(4,27);ctx.stroke();
  // Articulated talking mouth
  const mouthOpen=localSpeaking?(3+energy*15):1.5;
  const mouthW=24+energy*6;
  ctx.fillStyle="#070a10";ctx.strokeStyle=accent;ctx.lineWidth=2;
  ctx.beginPath();ctx.ellipse(0,56,mouthW,mouthOpen,0,0,Math.PI*2);ctx.fill();ctx.stroke();
  if(localSpeaking){
    ctx.fillStyle=accent;ctx.globalAlpha=0.85;
    ctx.fillRect(-mouthW*0.65,54.5,mouthW*1.3,3);
    ctx.globalAlpha=1;
  }
  ctx.restore();requestAnimationFrame(drawFace);
}
drawFace();
</script></body></html>"""
