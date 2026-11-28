AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Living Avatar</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:transparent;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh;-webkit-app-region:drag}
.pod{width:300px;background:rgba(16,18,24,.92);backdrop-filter:blur(18px);border:1.5px solid rgba(245,185,66,.55);border-radius:28px;padding:14px;box-shadow:0 20px 50px rgba(0,0,0,.65);transition:transform .3s ease,border-color .3s ease;position:relative}
.pod.listening{border-color:#34a853;box-shadow:0 0 32px rgba(52,168,83,.45)}
.pod.speaking{border-color:#f5b942;box-shadow:0 0 36px rgba(245,185,66,.55)}
.pod.collapsed{width:84px;height:84px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:20px;overflow:hidden;background:#0b0d12}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 2px 8px;font-size:11px;font-weight:700;letter-spacing:.06em;color:#9aa0a6}
.dot{width:8px;height:8px;border-radius:50%;background:#5f6368;display:inline-block;margin-right:6px}
.listening .dot{background:#34a853;box-shadow:0 0 8px #34a853}
.speaking .dot{background:#f5b942;box-shadow:0 0 8px #f5b942}
.controls{display:flex;gap:6px;-webkit-app-region:no-drag}
input{flex:1;background:#0d0f14;border:1px solid #2e323c;border-radius:10px;padding:8px 10px;color:#fff;font-size:12px;outline:none}
button{background:#f5b942;color:#121316;border:none;border-radius:10px;padding:8px 11px;font-weight:700;font-size:12px;cursor:pointer}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(18,19,22,.75);color:#e8eaed;border:1px solid #3c4043;width:24px;height:24px;border-radius:50%;padding:0;font-size:13px;-webkit-app-region:no-drag}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="320" height="320"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">STANDBY</span></span><span id="tier-txt">AUREN v5.3</span></div>
  <div class="controls"><input id="q" placeholder="Ask Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Talk</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt");
const img=new Image();img.src="/avatar";
let speaking=false,listening=false,blink=0,nextBlink=140,t=0;
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
async function sendPrompt(){const inp=document.getElementById("q"),text=inp.value.trim();if(!text)return;inp.value="";st.textContent="THINKING...";await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"stream",text})})}
const ws=new WebSocket((location.protocol==="https:"?"wss://":"ws://")+location.host+"/ws");
ws.onmessage=(e)=>{const d=JSON.parse(e.data),v=d.v5_cognitive||{};speaking=!!v.tts_speaking;listening=!!v.speech_detected;pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");st.textContent=speaking?"SPEAKING":listening?"LISTENING":"STANDBY"};
function loop(){
  t+=0.05;ctx.clearRect(0,0,320,320);
  const swayX=Math.sin(t*0.5)*3,swayY=Math.cos(t*0.7)*2.5;
  const energy=speaking?(0.45+0.55*Math.abs(Math.sin(t*4.2)*Math.cos(t*2.7))):(listening?0.22:0.06);
  ctx.save();ctx.translate(160+swayX,160+swayY);
  if(img.complete&&img.naturalWidth>0){ctx.drawImage(img,-156,-156,312,312)}
  // Cybernetic voice-reactive halo & lip-sync jaw resonance
  ctx.strokeStyle=speaking?"rgba(245,185,66,0.85)":listening?"rgba(52,168,83,0.85)":"rgba(138,180,248,0.35)";
  ctx.lineWidth=2+energy*5;ctx.beginPath();ctx.arc(0,0,144+energy*8,0,Math.PI*2);ctx.stroke();
  if(speaking){
    ctx.fillStyle="rgba(245,185,66,0.78)";
    const mouthH=4+energy*18,mouthW=26+energy*14;
    ctx.beginPath();ctx.ellipse(0,58,mouthW,mouthH,0,0,Math.PI*2);ctx.fill();
  }
  if(--nextBlink<=0){blink=7;nextBlink=130+Math.floor(Math.random()*120)}
  if(blink>0){blink--;ctx.fillStyle="rgba(16,18,24,0.82)";ctx.fillRect(-68,-34,54,12);ctx.fillRect(14,-34,54,12)}
  ctx.restore();requestAnimationFrame(loop);
}
loop();
</script></body></html>"""
