AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren 3D Interactive AI</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#06070b;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:342px;background:rgba(12,14,20,.96);border:1.5px solid rgba(255,208,80,.72);border-radius:30px;padding:14px;box-shadow:0 0 55px rgba(255,193,7,.28),0 24px 60px rgba(0,0,0,.9);transition:all .28s ease;position:relative}
.pod.listening{border-color:#ffe57f;box-shadow:0 0 58px rgba(255,215,64,.52)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 76px rgba(255,193,7,.78)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:#07080c}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block;touch-action:none}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 4px 6px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#e0b841}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12.5px;color:#f5edd6;max-height:62px;overflow-y:auto;margin-bottom:9px;line-height:1.42;padding:0 2px}
.controls{display:flex;gap:5px}
input{flex:1;min-width:0;background:#090b10;border:1px solid #42361b;border-radius:11px;padding:9px 10px;color:#fff8e1;font-size:12.5px;outline:none}
button{background:linear-gradient(135deg,#ffe082,#d49b27);color:#12100b;border:none;border-radius:11px;padding:9px 10px;font-weight:800;font-size:11.5px;cursor:pointer;white-space:nowrap}
button.sec{background:#211d13;color:#ffd54f;border:1px solid #4f3f1c}
button.sec.on{background:#ffd54f;color:#12100b}
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(16,14,10,.88);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="360" height="360"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">ATTUNED STANDBY</span></span><span id="emo-txt">SERENE</span></div>
  <div id="reply" class="reply">Tap Mic, See Screen, or speak below.</div>
  <div class="controls"><button id="micBtn" class="sec" onclick="toggleMic()">Mic</button><button id="scrBtn" class="sec" onclick="captureScreen()">Screen</button><input id="q" placeholder="Talk to Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Send</button></div>
</div>
<script>
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),emoEl=document.getElementById("emo-txt"),rep=document.getElementById("reply");
const portrait=new Image();portrait.src="/avatar";
let speaking=false,listening=false,thinking=false,emotion="serene",blink=0,nextBlink=125,t=0,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0,curNod=0;
let phonemeTimeline=[],speechStartMs=0,cachedVoices=[],screenStream=null;

if("speechSynthesis" in window){const lv=()=>{cachedVoices=window.speechSynthesis.getVoices()};lv();window.speechSynthesis.onvoiceschanged=lv}
function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING":listening?"LISTENING":thinking?"REFLECTING...":"ATTUNED STANDBY";
  emoEl.textContent=emotion.toUpperCase();
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*16;targetPitch=((e.clientY-r.top)/r.height-0.5)*12});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});

function pickWarmFemaleVoice(){
  const vs=cachedVoices.length?cachedVoices:window.speechSynthesis.getVoices();
  const prefs=[/ava|allison|samantha|victoria|karen|moira|tessa|serena/i,/aria|jenny|sonia|libby|natasha|sara|emma/i,/google uk english female/i,/female|woman/i,/google us english/i,/en-gb|en_gb|en-us|en_us/i];
  for(const rx of prefs){const h=vs.find(v=>(rx.test(v.name)||rx.test(v.lang))&&!/male|daniel|david|alex|fred/i.test(v.name));if(h)return h}
  return vs.find(v=>/en/i.test(v.lang))||vs||null;
}
function buildPhonemeEnvelope(text){
  const f=[];
  for(const ch of text.toLowerCase()){
    if("aou".includes(ch))f.push(0.95,0.75);
    else if("ei".includes(ch))f.push(0.65,0.45);
    else if("mbp".includes(ch))f.push(0.05,0.35);
    else if(",;:".includes(ch))f.push(0,0,0,0);
    else if(".!?".includes(ch))f.push(0,0,0,0,0,0);
    else if(ch===" ")f.push(0.08);
    else if(/[a-z]/.test(ch))f.push(0.38);
  }
  return f;
}
function speakEmotional(text,emo){
  emotion=emo||"serene";syncState();
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();
  phonemeTimeline=buildPhonemeEnvelope(text);
  const clauses=text.match(/[^.!?,;]+[.!?,;]*/g)||[text];
  const voice=pickWarmFemaleVoice();
  const emoProfile={
    joyful:{p:1.18,r:1.05,varP:0.08},
    passionate:{p:1.12,r:1.10,varP:0.10},
    sad:{p:0.86,r:0.82,varP:-0.05},
    empathetic:{p:0.95,r:0.88,varP:0.04},
    curious:{p:1.10,r:0.98,varP:0.09},
    serene:{p:1.02,r:0.94,varP:0.05}
  }[emotion]||{p:1.02,r:0.94,varP:0.05};
  let idx=0;
  function nextClause(){
    if(idx>=clauses.length){speaking=false;syncState();return}
    const part=clauses[idx++].trim();
    if(!part){nextClause();return}
    const u=new SpeechSynthesisUtterance(part);
    if(voice)u.voice=voice;
    const waveShift=Math.sin(idx*1.7)*emoProfile.varP;
    const qBoost=part.endsWith("?")?0.10:(part.endsWith("!")?0.06:0);
    u.pitch=Math.max(0.7,Math.min(1.45,emoProfile.p+waveShift+qBoost));
    u.rate=Math.max(0.75,Math.min(1.25,emoProfile.r+(part.endsWith("!")?0.05:0)));
    u.onstart=()=>{if(!speaking){speaking=true;thinking=false;speechStartMs=performance.now();syncState()}curNod=emotion==="joyful"?3.2:2.0};
    u.onend=()=>setTimeout(nextClause,/[,;]$/.test(part)?85:175);
    u.onerror=()=>{speaking=false;syncState()};
    window.speechSynthesis.speak(u);
  }
  nextClause();
}
async function captureScreen(){
  unlockAudio();
  if(!navigator.mediaDevices||!navigator.mediaDevices.getDisplayMedia){
    rep.textContent="Screen share requires Chrome on Android/Desktop.";return;
  }
  try{
    if(!screenStream){
      screenStream=await navigator.mediaDevices.getDisplayMedia({video:true});
      document.getElementById("scrBtn").classList.add("on");
      screenStream.getVideoTracks().onended=()=>{screenStream=null;document.getElementById("scrBtn").classList.remove("on")};
    }
    const vid=document.createElement("video");vid.srcObject=screenStream;await vid.play();
    const sc=document.createElement("canvas");sc.width=640;sc.height=Math.round(640*(vid.videoHeight/Math.max(1,vid.videoWidth)));
    sc.getContext("2d").drawImage(vid,0,0,sc.width,sc.height);
    const b64=sc.toDataURL("image/jpeg",0.7);
    thinking=true;syncState();
    const r=await fetch("/api/see-screen",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image_b64:b64})});
    const d=await r.json();
    rep.textContent=d.reply;thinking=false;speakEmotional(d.reply,d.emotion||"curious");
  }catch(err){thinking=false;syncState();rep.textContent="Screen vision cancelled or unavailable."}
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
    rep.textContent=d.reply;thinking=false;speakEmotional(d.reply,d.emotion||"serene");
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
  t+=0.04;curNod*=0.88;
  let targetJaw=0,wave=0.07;
  if(speaking&&phonemeTimeline.length>0){
    const fi=Math.floor((performance.now()-speechStartMs)/52);
    const amp=phonemeTimeline[fi%phonemeTimeline.length]||0;
    wave=0.22+amp*0.78;targetJaw=amp*13;
  }else if(listening){wave=0.28;targetJaw=0.4}
  curJaw+=(targetJaw-curJaw)*0.38;

  const autoX=speaking?Math.sin(t*1.15)*7.5:Math.sin(t*0.42)*4.5;
  const autoY=speaking?Math.sin(t*2.1)*4.5:(listening?4:Math.cos(t*0.48)*3)+curNod;
  curYaw+=(targetYaw+autoX-curYaw)*0.10;
  curPitch+=(targetPitch+autoY-curPitch)*0.10;

  ctx.clearRect(0,0,360,360);
  if(portrait.complete&&portrait.naturalWidth>0){
    // Layer 1: Outer head & radiant aura (opposite depth parallax)
    ctx.save();
    ctx.translate(180-curYaw*0.45,180-curPitch*0.35);
    ctx.scale(1.06,1.06);
    ctx.drawImage(portrait,-180,-180,360,360);
    ctx.restore();

    // Layer 2: 3D Mid-face (eyes, cheekbones, nose bridge move together in 3D space!)
    const midX=curYaw*1.15, midY=curPitch*0.95;
    ctx.save();
    ctx.beginPath();ctx.ellipse(180+midX,176+midY,78,96,0,0,Math.PI*2);ctx.clip();
    ctx.drawImage(portrait,-10+midX,-10+midY,380,380);
    ctx.restore();

    // Layer 3: Articulated 3D Lower Jaw & Chin (moves with mid-face + drops smoothly on phonemes)
    const jawY=midY+curJaw;
    ctx.save();
    ctx.beginPath();ctx.ellipse(180+midX,244+jawY*0.6,52,44,0,0,Math.PI);ctx.clip();
    ctx.fillStyle="#07080c";ctx.fillRect(126+midX,214+midY,108,16+curJaw);
    ctx.drawImage(portrait,-10+midX,-10+jawY,380,380);
    ctx.restore();
    if(curJaw>0.5){
      ctx.fillStyle="rgba(255,215,85,"+(0.38+wave*0.45)+")";
      ctx.beginPath();ctx.ellipse(180+midX,228+midY+curJaw*0.38,20+wave*5,1.4+curJaw*0.36,0,0,Math.PI*2);ctx.fill();
    }

    // Exact aligned Gold Orb Eyes & Eyelids locked to Layer 2 coordinates
    const eyes=[{x:135+midX,y:152+midY},{x:225+midX,y:152+midY}];
    ctx.save();ctx.globalCompositeOperation="screen";
    for(const pt of eyes){
      const g=ctx.createRadialGradient(pt.x,pt.y,1,pt.x,pt.y,21+wave*13);
      g.addColorStop(0,"rgba(255,250,215,"+(0.42+wave*0.48)+")");
      g.addColorStop(0.45,"rgba(255,193,7,"+(0.22+wave*0.32)+")");
      g.addColorStop(1,"rgba(255,179,0,0)");
      ctx.fillStyle=g;ctx.beginPath();ctx.arc(pt.x,pt.y,21+wave*13,0,Math.PI*2);ctx.fill();
    }
    ctx.restore();

    if(--nextBlink<=0){blink=6;nextBlink=125+Math.floor(Math.random()*115)}
    if(blink>0){
      blink--;const lid=Math.sin((blink/6)*Math.PI)*11;
      ctx.fillStyle="rgba(18,20,27,0.92)";
      for(const pt of eyes){ctx.beginPath();ctx.ellipse(pt.x,pt.y,21,lid,0,0,Math.PI*2);ctx.fill()}
    }
  }
  requestAnimationFrame(animateAvatar);
}
animateAvatar();
</script></body></html>"""
