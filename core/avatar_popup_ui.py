AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Living Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:transparent;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh;-webkit-app-region:drag}
.pod{width:310px;background:rgba(16,18,24,.92);backdrop-filter:blur(18px);border:1.5px solid rgba(245,185,66,.55);border-radius:28px;padding:14px;box-shadow:0 20px 50px rgba(0,0,0,.65);transition:all .28s ease;position:relative}
.pod.listening{border-color:#34a853;box-shadow:0 0 32px rgba(52,168,83,.45)}
.pod.speaking{border-color:#f5b942;box-shadow:0 0 36px rgba(245,185,66,.55)}
.pod.collapsed{width:84px;height:84px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:20px;overflow:hidden;background:#0b0d12}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 2px 6px;font-size:11px;font-weight:700;letter-spacing:.06em;color:#9aa0a6}
.dot{width:8px;height:8px;border-radius:50%;background:#5f6368;display:inline-block;margin-right:6px}
.listening .dot{background:#34a853;box-shadow:0 0 8px #34a853}
.speaking .dot{background:#f5b942;box-shadow:0 0 8px #f5b942}
.reply{font-size:11px;color:#cbd5e1;max-height:42px;overflow-y:auto;margin-bottom:8px;line-height:1.35;-webkit-app-region:no-drag}
.controls{display:flex;gap:6px;-webkit-app-region:no-drag}
input{flex:1;min-width:0;background:#0d0f14;border:1px solid #2e323c;border-radius:10px;padding:8px 10px;color:#fff;font-size:12px;outline:none}
button{background:#f5b942;color:#121316;border:none;border-radius:10px;padding:8px 10px;font-weight:700;font-size:12px;cursor:pointer}
button.mic{background:#2e323c;color:#e8eaed}
button.mic.on{background:#34a853;color:#fff}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(18,19,22,.75);color:#e8eaed;border:1px solid #3c4043;width:24px;height:24px;border-radius:50%;padding:0;font-size:13px;-webkit-app-region:no-drag}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="320" height="320"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">STANDBY</span></span><span id="tier-txt">AUREN v5.3</span></div>
  <div id="reply" class="reply">Ready. Tap Mic or type below.</div>
  <div class="controls"><button id="micBtn" class="mic" onclick="toggleMic()">Mic</button><input id="q" placeholder="Ask Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),rep=document.getElementById("reply");
const img=new Image();img.src="/avatar";
let wsSpeaking=false,wsListening=false,localSpeaking=false,localListening=false,blink=0,nextBlink=140,t=0;
function syncState(){const sp=wsSpeaking||localSpeaking,li=wsListening||localListening;pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(sp?" speaking":li?" listening":"");st.textContent=sp?"SPEAKING":li?"LISTENING":"STANDBY"}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function speakWeb(text){if(!("speechSynthesis" in window)||!text)return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.rate=1.02;u.pitch=0.92;u.onstart=()=>{localSpeaking=true;syncState()};u.onend=u.onerror=()=>{localSpeaking=false;syncState()};window.speechSynthesis.speak(u)}
async function sendPrompt(overrideText){const inp=document.getElementById("q"),text=(overrideText||inp.value).trim();if(!text)return;if(!overrideText)inp.value="";st.textContent="THINKING...";const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text})});const d=await r.json();const answer=d.reply||JSON.stringify(d);rep.textContent=answer;speakWeb(answer)}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){if(!SR){rep.textContent="Use Chrome/Safari for native mic capture.";return}if(localListening&&recog){recog.stop();return}recog=new SR();recog.lang="en-US";recog.interimResults=false;recog.onstart=()=>{localListening=true;document.getElementById("micBtn").classList.add("on");syncState()};recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};recog.onend=recog.onerror=()=>{localListening=false;document.getElementById("micBtn").classList.remove("on");syncState()};recog.start()}
const ws=new WebSocket((location.protocol==="https:"?"wss://":"ws://")+location.host+"/ws");
ws.onmessage=(e)=>{const d=JSON.parse(e.data),v=d.v5_cognitive||{};wsSpeaking=!!v.tts_speaking;wsListening=!!v.speech_detected;syncState()};
function loop(){
  t+=0.05;ctx.clearRect(0,0,320,320);const sp=wsSpeaking||localSpeaking,li=wsListening||localListening;
  const swayX=Math.sin(t*0.5)*3,swayY=Math.cos(t*0.7)*2.5;
  const energy=sp?(0.45+0.55*Math.abs(Math.sin(t*4.2)*Math.cos(t*2.7))):(li?0.22:0.06);
  ctx.save();ctx.translate(160+swayX,160+swayY);
  if(img.complete&&img.naturalWidth>0){ctx.drawImage(img,-156,-156,312,312)}
  ctx.strokeStyle=sp?"rgba(245,185,66,0.85)":li?"rgba(52,168,83,0.85)":"rgba(138,180,248,0.35)";
  ctx.lineWidth=2+energy*5;ctx.beginPath();ctx.arc(0,0,144+energy*8,0,Math.PI*2);ctx.stroke();
  if(sp){ctx.fillStyle="rgba(245,185,66,0.78)";const mouthH=4+energy*18,mouthW=26+energy*14;ctx.beginPath();ctx.ellipse(0,58,mouthW,mouthH,0,0,Math.PI*2);ctx.fill()}
  if(--nextBlink<=0){blink=7;nextBlink=130+Math.floor(Math.random()*120)}
  if(blink>0){blink--;ctx.fillStyle="rgba(16,18,24,0.82)";ctx.fillRect(-68,-34,54,12);ctx.fillRect(14,-34,54,12)}
  ctx.restore();requestAnimationFrame(loop);
}
loop();
</script></body></html>"""
