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
    <canvas id="cv" width="512" height="512"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">ATTUNED STANDBY</span></span><span id="emo-txt">SERENE</span></div>
  <div id="reply" class="reply">Tap Mic, Screen, or speak below.</div>
  <div class="controls"><button id="micBtn" class="sec" onclick="toggleMic()">Mic</button><button id="scrBtn" class="sec" onclick="captureScreen()">Screen</button><input id="q" placeholder="Talk to Auren..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Send</button></div>
</div>
<script>
const cv=document.getElementById("cv"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),emoEl=document.getElementById("emo-txt"),rep=document.getElementById("reply");
let speaking=false,listening=false,thinking=false,emotion="serene",blinkAmt=0,nextBlink=130,t=0,audioUnlocked=false;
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
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*1.4;targetPitch=((e.clientY-r.top)/r.height-0.5)*1.2});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});
function pickWarmFemaleVoice(){
  const vs=cachedVoices.length?cachedVoices:window.speechSynthesis.getVoices();
  const prefs=[/ava|allison|samantha|victoria|karen|moira|tessa|serena/i,/aria|jenny|sonia|libby|natasha|sara|emma/i,/google uk english female/i,/female|woman/i,/google us english/i,/en-gb|en_gb|en-us|en_us/i];
  for(const rx of prefs){const h=vs.find(v=>(rx.test(v.name)||rx.test(v.lang))&&!/male|daniel|david|alex|fred/i.test(v.name));if(h)return h}
  return vs.find(v=>/en/i.test(v.lang))||vs[0]||null;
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
    joyful:{p:1.25,r:1.06,varP:0.10},
    passionate:{p:1.18,r:1.13,varP:0.12},
    sad:{p:0.82,r:0.79,varP:-0.07},
    empathetic:{p:0.92,r:0.86,varP:0.06},
    curious:{p:1.16,r:0.98,varP:0.11},
    serene:{p:1.05,r:0.93,varP:0.06}
  }[emotion]||{p:1.05,r:0.93,varP:0.06};
  let idx=0;
  function nextClause(){
    if(idx>=clauses.length){speaking=false;syncState();return}
    const part=clauses[idx++].trim();
    if(!part){nextClause();return}
    const u=new SpeechSynthesisUtterance(part);
    if(voice)u.voice=voice;
    const waveShift=Math.sin(idx*1.8)*emoProfile.varP;
    const qBoost=part.endsWith("?")?0.14:(part.endsWith("!")?0.09:0);
    u.pitch=Math.max(0.65,Math.min(1.55,emoProfile.p+waveShift+qBoost));
    u.rate=Math.max(0.72,Math.min(1.30,emoProfile.r+(part.endsWith("!")?0.06:0)));
    u.onstart=()=>{if(!speaking){speaking=true;thinking=false;speechStartMs=performance.now();syncState()}curNod=emotion==="joyful"?0.25:0.15};
    u.onend=()=>setTimeout(nextClause,/[,;]$/.test(part)?85:175);
    u.onerror=()=>{speaking=false;syncState()};
    window.speechSynthesis.speak(u);
  }
  nextClause();
}
async function captureScreen(){
  unlockAudio();
  if(!navigator.mediaDevices||!navigator.mediaDevices.getDisplayMedia){rep.textContent="Screen share requires Chrome on Android/Desktop.";return}
  try{
    if(!screenStream){
      screenStream=await navigator.mediaDevices.getDisplayMedia({video:true});
      document.getElementById("scrBtn").classList.add("on");
      screenStream.getVideoTracks()[0].onended=()=>{screenStream=null;document.getElementById("scrBtn").classList.remove("on")};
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
  recog.onresult=(e)=>{const spoken=e.results[0][0].transcript;rep.textContent="You: "+spoken;sendPrompt(spoken)};
  recog.onend=recog.onerror=()=>{listening=false;document.getElementById("micBtn").classList.remove("on");syncState()};
  recog.start();
}
const gl=cv.getContext("webgl");
const vsSrc="attribute vec2 p;varying vec2 vUv;void main(){vUv=vec2(p.x*0.5+0.5,0.5-p.y*0.5);gl_Position=vec4(p,0.0,1.0);}";
const fsSrc=`precision mediump float;
varying vec2 vUv;
uniform sampler2D uTex;
uniform vec2 uRot;
uniform float uJaw;
uniform float uBlink;
uniform float uEnergy;
void main(){
  vec2 c=vUv-vec2(0.5,0.47);
  float head=exp(-dot(c*vec2(3.4,2.5),c*vec2(3.4,2.5)));
  vec2 nc=vUv-vec2(0.5,0.51);
  float nose=exp(-dot(nc*vec2(15.0,8.5),nc*vec2(15.0,8.5)))*0.75;
  float depth=clamp(head*0.85+nose,0.0,1.0);
  vec2 uv=vUv-uRot*depth*0.055;
  uv=(uv-0.5)*(0.96-uEnergy*0.015)+0.5;
  float jawX=smoothstep(0.18,0.04,abs(uv.x-0.5));
  float jawY=smoothstep(0.60,0.64,uv.y)*(1.0-smoothstep(0.75,0.84,uv.y));
  float jawMask=jawX*jawY;
  float mouthGap=0.0;
  if(uJaw>0.02){
    float openAmt=uJaw*0.032;
    if(uv.y>0.614){
      float distFromLip=uv.y-0.614;
      if(distFromLip<openAmt*jawX){mouthGap=1.0;}
      else{uv.y-=openAmt*jawMask;}
    }
  }
  vec4 col=texture2D(uTex,clamp(uv,0.002,0.998));
  if(mouthGap>0.5){
    float glow=smoothstep(0.075,0.0,abs(uv.x-0.5));
    col.rgb=mix(vec3(0.03,0.035,0.05),vec3(1.0,0.82,0.28),glow*(0.45+uEnergy*0.5));
  }
  vec2 eL=(uv-vec2(0.378,0.422))*vec2(1.0,1.6);
  vec2 eR=(uv-vec2(0.622,0.422))*vec2(1.0,1.6);
  float dL=length(eL), dR=length(eR);
  float eyeGlow=(exp(-dL*dL*220.0)+exp(-dR*dR*220.0))*uEnergy*0.65;
  col.rgb+=vec3(1.0,0.82,0.25)*eyeGlow;
  if(uBlink>0.01){
    float lidH=0.034*uBlink;
    float inEyeL=step(abs(uv.x-0.378),0.055)*step(abs(uv.y-0.422),lidH);
    float inEyeR=step(abs(uv.x-0.622),0.055)*step(abs(uv.y-0.422),lidH);
    float lidMask=clamp(inEyeL+inEyeR,0.0,1.0);
    col.rgb=mix(col.rgb,vec3(0.09,0.10,0.13),lidMask*0.92);
  }
  float auraMask=smoothstep(0.28,0.52,length(vUv-vec2(0.5,0.46)));
  col.rgb+=vec3(1.0,0.78,0.20)*auraMask*uEnergy*0.22;
  gl_FragColor=col;
}`;
function mkShader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);return s}
const prog=gl.createProgram();
gl.attachShader(prog,mkShader(gl.VERTEX_SHADER,vsSrc));
gl.attachShader(prog,mkShader(gl.FRAGMENT_SHADER,fsSrc));
gl.linkProgram(prog);gl.useProgram(prog);
const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
const loc=gl.getAttribLocation(prog,"p");gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
const portrait=new Image();portrait.crossOrigin="anonymous";
portrait.onload=()=>{gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,portrait)};
portrait.src="/avatar";
const uRot=gl.getUniformLocation(prog,"uRot"),uJaw=gl.getUniformLocation(prog,"uJaw"),uBlink=gl.getUniformLocation(prog,"uBlink"),uEnergy=gl.getUniformLocation(prog,"uEnergy");
function renderLoop(){
  t+=0.04;curNod*=0.88;
  let targetJaw=0,energy=0.12;
  if(speaking&&phonemeTimeline.length>0){
    const fi=Math.floor((performance.now()-speechStartMs)/52);
    const amp=phonemeTimeline[fi%phonemeTimeline.length]||0;
    energy=0.25+amp*0.75;targetJaw=amp;
  }else if(listening){energy=0.35;targetJaw=0.04}
  curJaw+=(targetJaw-curJaw)*0.36;
  const autoX=speaking?Math.sin(t*1.1)*0.42:Math.sin(t*0.4)*0.24;
  const autoY=speaking?Math.sin(t*2.0)*0.24:(listening?0.22:Math.cos(t*0.45)*0.16)+curNod;
  curYaw+=(targetYaw+autoX-curYaw)*0.10;
  curPitch+=(targetPitch+autoY-curPitch)*0.10;
  if(--nextBlink<=0){blinkAmt=1.0;nextBlink=130+Math.floor(Math.random()*115)}
  if(blinkAmt>0){blinkAmt=Math.max(0,blinkAmt-0.16)}
  const lidCurve=Math.sin(blinkAmt*Math.PI);
  gl.uniform2f(uRot,curYaw,curPitch);
  gl.uniform1f(uJaw,curJaw);
  gl.uniform1f(uBlink,lidCurve);
  gl.uniform1f(uEnergy,energy);
  gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  requestAnimationFrame(renderLoop);
}
renderLoop();
</script></body></html>"""
