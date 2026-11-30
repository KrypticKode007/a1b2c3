AVATAR_POPUP_HTML = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren 3D Interactive AI</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#06070b;font-family:-apple-system,sans-serif;overflow:hidden;display:flex;align-items:center;justify-content:center;height:100vh}
.pod{width:350px;background:rgba(12,14,20,.96);border:1.5px solid rgba(255,208,80,.72);border-radius:30px;padding:14px;box-shadow:0 0 55px rgba(255,193,7,.28),0 24px 60px rgba(0,0,0,.9);transition:all .28s ease;position:relative}
.pod.listening{border-color:#ffe57f;box-shadow:0 0 58px rgba(255,215,64,.52)}
.pod.speaking{border-color:#ffca28;box-shadow:0 0 76px rgba(255,193,7,.78)}
.pod.collapsed{width:88px;height:88px;border-radius:50%;padding:6px;cursor:pointer}
.pod.collapsed .controls,.pod.collapsed .status-row,.pod.collapsed .reply{display:none}
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:radial-gradient(circle at 50% 45%,#2c210e 0%,#0b0d14 70%,#050609 100%)}
.pod.collapsed .stage{border-radius:50%}
canvas{width:100%;height:100%;display:block;touch-action:none}
.status-row{display:flex;justify-content:space-between;align-items:center;margin:10px 4px 6px;font-size:10.5px;font-weight:700;letter-spacing:.07em;color:#e0b841}
.dot{width:8px;height:8px;border-radius:50%;background:#b8860b;display:inline-block;margin-right:6px}
.listening .dot,.speaking .dot{background:#ffd54f;box-shadow:0 0 10px #ffd54f}
.reply{font-size:12.5px;color:#f5edd6;max-height:66px;overflow-y:auto;margin-bottom:9px;line-height:1.42;padding:0 2px}
.controls{display:flex;gap:4px}
input{flex:1;min-width:0;background:#090b10;border:1px solid #42361b;border-radius:11px;padding:8px 9px;color:#fff8e1;font-size:12px;outline:none}
button{background:linear-gradient(135deg,#ffe082,#d49b27);color:#12100b;border:none;border-radius:11px;padding:8px 8px;font-weight:800;font-size:11px;cursor:pointer;white-space:nowrap}
button.sec{background:#211d13;color:#ffd54f;border:1px solid #4f3f1c}
button.sec.on{background:#ffd54f;color:#12100b}
.lic-box{display:none;margin-top:8px;padding:8px;background:#0a0c12;border:1px solid #4f3f1c;border-radius:12px}.lic-box.open{display:flex;gap:4px;align-items:center}.lic-tag{font-size:10px;color:#ffd54f;font-weight:700;margin-left:6px}.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(16,14,10,.88);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">-</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="512" height="512"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">AUREN 3D READY</span></span><span id="emo-txt">HARMONY</span></div>
  <div id="reply" class="reply">I am Auren, here to serve humanity in harmony and balance. How can I help you?</div>
  <div class="controls"><button id="micBtn" class="sec" onclick="toggleMic()">Mic</button><button class="sec" onclick="sendPrompt('Study human vocal folds and mouth positioning')">Study</button><button class="sec" onclick="cycleVoice()">Vox</button><button id="scrBtn" class="sec" onclick="captureScreen()">Screen</button><button id="keyBtn" class="sec" onclick="toggleLic()" title="Activate Pro License">Key</button><button id="eyeBtn" class="sec" onclick="captureWorldEye()" title="Off-Screen Camera Vision">Eye</button><input id="q" placeholder="Talk..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Send</button></div>
  <div id="licensePanel" class="lic-box"><select id="licProv" style="background:#14120c;color:#ffd54f;border:1px solid #4f3f1c;border-radius:8px;padding:6px;font-size:11px"><option value="lemonsqueezy">Lemon</option><option value="gumroad">Gumroad</option></select><input id="licKey" placeholder="License Key..." style="padding:6px 8px;font-size:11px"><button onclick="activateLicense()">Activate</button></div>
</div>
<script>
const cv=document.getElementById("cv"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),emoEl=document.getElementById("emo-txt"),rep=document.getElementById("reply");
let speaking=false,listening=false,thinking=false,emotion="serene",blinkAmt=0,nextBlinkMs=performance.now()+2200,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0,curSpread=0,curLipRound=0,curSmile=0.20,curBrow=0.08,curNod=0;
let motor={smile_pull:0.20,brow_bias:0.08,expressiveness:1.05,articulation_depth:1.05,pitch_offset:0.0,rate_offset:0.0};
let activeWord=null,cachedVoices=[],lockedVoiceURI=localStorage.getItem("auren_voice_uri")||"",screenStream=null;
let userMicLevel=0,micStats={samples:0,energySum:0,brightSum:0,startMs:0},audioCtx=null,micStream=null,analyser=null;

function getLockedFemaleVoice(){
  if(!("speechSynthesis" in window))return null;
  const all=window.speechSynthesis.getVoices();
  if(!all.length)return null;
  cachedVoices=all.filter(v=>/en/i.test(v.lang));
  if(!cachedVoices.length)cachedVoices=all;
  if(lockedVoiceURI){
    const exact=cachedVoices.find(v=>(v.voiceURI||v.name)===lockedVoiceURI);
    if(exact)return exact;
  }
  const prefs=[/google uk english female/i,/ava|samantha|victoria|aria|jenny|sonia|serena|allison|karen|moira|tessa/i,/female|woman/i,/google us english/i];
  let chosen=null;
  for(const rx of prefs){
    chosen=cachedVoices.find(v=>rx.test(v.name)&&!/male|daniel|david|alex|fred|jorge|thomas/i.test(v.name));
    if(chosen)break;
  }
  if(!chosen)chosen=cachedVoices.find(v=>!/male|daniel|david|alex|fred/i.test(v.name))||cachedVoices.at(0)||null;
  if(chosen){lockedVoiceURI=chosen.voiceURI||chosen.name;localStorage.setItem("auren_voice_uri",lockedVoiceURI);}
  return chosen;
}
if("speechSynthesis" in window){getLockedFemaleVoice();window.speechSynthesis.onvoiceschanged=getLockedFemaleVoice;}
function cycleVoice(){
  getLockedFemaleVoice();
  const femList=cachedVoices.filter(v=>!/male|daniel|david|alex|fred|jorge|thomas/i.test(v.name));
  const pool=femList.length?femList:cachedVoices;
  if(!pool.length){rep.textContent="No TTS voices available.";return;}
  const curIdx=pool.findIndex(v=>(v.voiceURI||v.name)===lockedVoiceURI);
  const next=pool[(curIdx+1)%pool.length];
  lockedVoiceURI=next.voiceURI||next.name;
  localStorage.setItem("auren_voice_uri",lockedVoiceURI);
  rep.textContent="Locked voice: "+next.name;
  speakEmotional("This is my locked voice. I will keep this exact voice for you.",emotion);
}
function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING":listening?"LISTENING":thinking?"ATTUNING...":"AUREN 3D READY";
  emoEl.textContent=emotion.toUpperCase();
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"-";}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true;}
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*1.25;targetPitch=((e.clientY-r.top)/r.height-0.5)*1.05;});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0;});
function wordToVisemes(word){
  const clean=String(word||"").toLowerCase().replace(/[^a-z]/g,"");
  if(!clean)return [];
  const tokens=clean.match(/[aeiouy]+|[^aeiouy]+/g)||[clean];
  const out=[];
  for(const tok of tokens){
    if(/[o]/.test(tok)) out.push({open:0.95,spread:-0.45,round:0.85});
    else if(/[u]/.test(tok)) out.push({open:0.72,spread:-0.55,round:1.0});
    else if(/[a]/.test(tok)) out.push({open:1.0,spread:0.22,round:0.0});
    else if(/[ei]/.test(tok)) out.push({open:0.65,spread:0.60,round:0.0});
    else if(/[y]/.test(tok)) out.push({open:0.50,spread:0.45,round:0.0});
    else if(/^[mbp]/.test(tok)) out.push({open:0.0,spread:-0.15,round:0.25});
    else if(/^[fv]/.test(tok)) out.push({open:0.18,spread:0.35,round:0.0});
    else if(/^[wq]/.test(tok)) out.push({open:0.35,spread:-0.50,round:0.90});
    else out.push({open:0.32,spread:0.12,round:0.0});
  }
  out.push({open:0.06,spread:0.0,round:0.0});
  return out;
}
function scheduleWordLipSync(word,rate){
  const vis=wordToVisemes(word);
  if(!vis.length)return;
  const msPerVis=Math.max(58,Math.min(135,(88/Math.max(0.65,rate))));
  activeWord={vis,start:performance.now(),msPerVis};
}
function speakEmotional(text,emo){
  emotion=emo||"serene";syncState();
  if(!("speechSynthesis" in window)||!text)return;
  window.speechSynthesis.cancel();activeWord=null;
  const voice=getLockedFemaleVoice();
  const phrases=text.match(/[^.!?,;:]+[.!?,;:]*/g)||[text];
  const baseP=1.06+(motor.pitch_offset||0);
  const baseR=0.94+(motor.rate_offset||0);
  const swing=0.13*(motor.expressiveness||1.0);
  let idx=0,boundaryFired=false,fallbackTimer=null;
  function clearFallback(){if(fallbackTimer){clearInterval(fallbackTimer);fallbackTimer=null;}}
  function speakNextPhrase(){
    clearFallback();
    if(idx>=phrases.length){speaking=false;activeWord=null;syncState();return;}
    const part=phrases[idx++].trim();
    if(!part){speakNextPhrase();return;}
    const u=new SpeechSynthesisUtterance(part);
    if(voice)u.voice=voice;
    const isQ=part.endsWith("?"),isEx=part.endsWith("!"),isPause=/[,;:]$/.test(part);
    const wave=Math.sin(idx*2.1)*swing;
    const rate=Math.max(0.72,Math.min(1.30,baseR+(isEx?0.06:(isPause?-0.04:0))+(idx%2===0?0.03:-0.03)));
    const pitch=Math.max(0.65,Math.min(1.62,baseP+wave+(isQ?0.19:(isEx?0.11:(isPause?0.05:-0.04)))));
    u.rate=rate;u.pitch=pitch;
    u.onstart=()=>{
      if(!speaking){speaking=true;thinking=false;syncState();}
      curNod=isQ?0.22:0.14;
      const words=part.split(/\s+/).filter(Boolean);
      let wi=0;
      if(words.length>0)scheduleWordLipSync(words.at(0),rate);
      const stepMs=Math.max(150,Math.round(56000/(155*rate)));
      fallbackTimer=setInterval(()=>{if(boundaryFired)return;wi++;if(wi<words.length)scheduleWordLipSync(words.at(wi),rate);},stepMs);
    };
    u.onboundary=(e)=>{if(e.name==="word"||typeof e.charIndex==="number"){boundaryFired=true;const m=part.slice(e.charIndex).match(/^[^\s.!?,;:]+/);if(m&&m.at(0))scheduleWordLipSync(m.at(0),rate);}};
    u.onend=()=>{clearFallback();activeWord=null;setTimeout(speakNextPhrase,isPause?70:155);};
    u.onerror=()=>{clearFallback();speaking=false;activeWord=null;syncState();};
    window.speechSynthesis.speak(u);
  }
  speakNextPhrase();
}
async function startAcousticMonitor(){
  try{
    if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia)return;
    micStream=await navigator.mediaDevices.getUserMedia({audio:true});
    audioCtx=new (window.AudioContext||window.webkitAudioContext)();
    const src=audioCtx.createMediaStreamSource(micStream);
    analyser=audioCtx.createAnalyser();analyser.fftSize=256;
    src.connect(analyser);
    micStats={samples:0,energySum:0,brightSum:0,startMs:performance.now()};
  }catch(e){}
}
function stopAcousticMonitor(spokenText){
  let profile=null;
  if(micStats.samples>0){
    const durSec=Math.max(0.5,(performance.now()-micStats.startMs)/1000);
    const words=(spokenText||"").trim().split(/\s+/).filter(Boolean).length;
    profile={energy:micStats.energySum/micStats.samples,brightness:micStats.brightSum/micStats.samples,wpm:(words/durSec)*60};
  }
  userMicLevel=0;
  if(micStream){micStream.getTracks().forEach(tr=>tr.stop());micStream=null;}
  if(audioCtx){audioCtx.close().catch(()=>{});audioCtx=null;analyser=null;}
  return profile;
}
async function captureWorldEye(){
  unlockAudio();
  if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){rep.textContent="Camera requires Chrome/Safari.";return;}
  try{
    const cam=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"}});
    const vid=document.createElement("video");vid.srcObject=cam;await vid.play();
    const sc=document.createElement("canvas");sc.width=640;sc.height=480;
    sc.getContext("2d").drawImage(vid,0,0,640,480);
    cam.getTracks().forEach(t=>t.stop());
    thinking=true;syncState();
    const r=await fetch("/api/see-screen",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image_b64:sc.toDataURL("image/jpeg",0.7),source:"world_vision"})});
    const d=await r.json();
    rep.textContent=d.reply;thinking=false;speakEmotional(d.reply,d.emotion||"curious");
  }catch(e){thinking=false;syncState();rep.textContent="Off-screen camera access cancelled.";}
}
async function captureScreen(){
  unlockAudio();
  if(!navigator.mediaDevices||!navigator.mediaDevices.getDisplayMedia){rep.textContent="Screen share requires Chrome on Android/Desktop.";return;}
  try{
    if(!screenStream){screenStream=await navigator.mediaDevices.getDisplayMedia({video:true});document.getElementById("scrBtn").classList.add("on");screenStream.getVideoTracks().at(0).onended=()=>{screenStream=null;document.getElementById("scrBtn").classList.remove("on");};}
    const vid=document.createElement("video");vid.srcObject=screenStream;await vid.play();
    const sc=document.createElement("canvas");sc.width=640;sc.height=Math.round(640*(vid.videoHeight/Math.max(1,vid.videoWidth)));
    sc.getContext("2d").drawImage(vid,0,0,sc.width,sc.height);
    thinking=true;syncState();
    const r=await fetch("/api/see-screen",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image_b64:sc.toDataURL("image/jpeg",0.7)})});
    const d=await r.json();
    rep.textContent=d.reply;thinking=false;speakEmotional(d.reply,d.emotion||"curious");
  }catch(err){thinking=false;syncState();rep.textContent="Screen vision cancelled or unavailable.";}
}
function toggleLic(){document.getElementById("licensePanel").classList.toggle("open");}
async function activateLicense(){
  const key=String(document.getElementById("licKey").value||"").trim();
  const provider=document.getElementById("licProv").value||"lemonsqueezy";
  if(!key){rep.textContent="Enter a Lemon Squeezy or Gumroad license key.";return;}
  rep.textContent="Validating license...";
  try{
    const r=await fetch("/api/license/activate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({license_key:key,provider})});
    const d=await r.json();
    if(d.valid||d.ok){
      rep.textContent="Activated "+String(d.tier||"PRO").toUpperCase()+" Edition ("+(d.key_masked||"active")+").";
      document.getElementById("licensePanel").classList.remove("open");
      speakEmotional("Thank you! Your "+String(d.tier||"Pro")+" workstation license is now active.","joyful");
    }else{
      rep.textContent=d.error||"License validation failed.";
    }
  }catch(e){rep.textContent="License check failed.";}
}
async function sendPrompt(overrideText,vocalProfile){
  unlockAudio();
  const inp=document.getElementById("q"),text=String(overrideText||inp.value||"").trim();
  if(!text)return;
  if(!overrideText)inp.value="";
  thinking=true;syncState();
  try{
    const r=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"ask",text,vocal_profile:vocalProfile||null})});
    const d=await r.json();
    if(d.motor)motor=Object.assign(motor,d.motor);
    rep.textContent=d.reply;thinking=false;speakEmotional(d.reply,d.emotion||"serene");
  }catch(err){thinking=false;syncState();rep.textContent="I am right here with you.";}
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recog=null;
function toggleMic(){
  unlockAudio();
  if(!SR){rep.textContent="Use Chrome/Safari for native voice mic.";return;}
  if(listening&&recog){recog.stop();return;}
  recog=new SR();recog.lang="en-US";recog.interimResults=false;
  let captured="";
  recog.onstart=()=>{listening=true;document.getElementById("micBtn").classList.add("on");syncState();startAcousticMonitor();};
  recog.onresult=(e)=>{captured=e.results.item(0).item(0).transcript;rep.textContent="You: "+captured;};
  recog.onend=recog.onerror=()=>{
    listening=false;document.getElementById("micBtn").classList.remove("on");syncState();
    const prof=stopAcousticMonitor(captured);
    if(captured)sendPrompt(captured,prof);
  };
  recog.start();
}
const gl=cv.getContext("webgl");
let prog=null,tex=null,uRot=null,uJaw=null,uMouthY=null,uSpread=null,uRound=null,uSmile=null,uBrow=null,uBlink=null,uEnergy=null;
if(gl){
  const vsSrc="attribute vec2 p;varying vec2 vUv;void main(){vUv=vec2(p.x*0.5+0.5,0.5-p.y*0.5);gl_Position=vec4(p,0.0,1.0);}";
  const fsSrc=`precision mediump float;
  varying vec2 vUv;
  uniform sampler2D uTex;
  uniform vec2 uRot;
  uniform float uJaw;
  uniform float uMouthY;
  uniform float uSpread;
  uniform float uRound;
  uniform float uSmile;
  uniform float uBrow;
  uniform float uBlink;
  uniform float uEnergy;
  void main(){
    vec2 c=vUv-vec2(0.5,0.47);
    float head=exp(-dot(c*vec2(3.4,2.5),c*vec2(3.4,2.5)));
    vec2 nc=vUv-vec2(0.5,0.51);
    float nose=exp(-dot(nc*vec2(15.0,8.5),nc*vec2(15.0,8.5)))*0.75;
    float depth=clamp(head*0.85+nose,0.0,1.0);
    vec2 uv=vUv-uRot*depth*0.048;
    uv=(uv-0.5)*(0.968-uEnergy*0.008)+0.5;
    float browZone=exp(-pow((uv.y-0.365)*26.0,2.0))*smoothstep(0.52,0.32,abs(uv.x-0.5));
    uv.y+=uBrow*0.015*browZone;
    float cornerDist=abs(abs(uv.x-0.5)-0.062);
    float cornerMask=exp(-cornerDist*cornerDist*850.0)*exp(-pow((uv.y-uMouthY)*26.0,2.0));
    uv.y+=uSmile*0.018*cornerMask;
    float mouthY=uMouthY;
    float halfW=0.066*(1.0+uSpread*0.26-uRound*0.24);
    float dx=(uv.x-0.5)/halfW;
    float arch=pow(clamp(1.0-dx*dx,0.0,1.0),1.45);
    float dy=uv.y-mouthY;
    float upperOpen=uJaw*0.008*arch;
    float lowerOpen=uJaw*0.025*arch;
    float cavityBlend=0.0;
    float periOral=exp(-dy*dy*900.0)*exp(-dx*dx*0.95);
    uv.x-=(uv.x-0.5)*(uSpread*0.16-uRound*0.22)*periOral;
    if(uJaw>0.005 && abs(dx)<1.18){
      if(dy>=-upperOpen && dy<=lowerOpen){
        float dTop=smoothstep(-upperOpen,-upperOpen+0.0032,dy);
        float dBot=1.0-smoothstep(lowerOpen-0.0032,lowerOpen,dy);
        float dSide=smoothstep(1.06,0.88,abs(dx));
        cavityBlend=dTop*dBot*dSide;
      }else if(dy>lowerOpen){
        uv.y-=lowerOpen*exp(-(dy-lowerOpen)*15.5)*exp(-dx*dx*0.75);
      }else{
        uv.y+=upperOpen*exp(-(-upperOpen-dy)*44.0)*exp(-dx*dx*1.3);
      }
    }
    vec4 col=texture2D(uTex,clamp(uv,0.002,0.998));
    if(cavityBlend>0.01){
      float normY=(dy+upperOpen)/max(0.001,upperOpen+lowerOpen);
      float teethMask=smoothstep(0.38,0.12,normY)*smoothstep(0.85,0.25,abs(dx))*smoothstep(0.25,0.65,uJaw);
      vec3 innerMouth=mix(vec3(0.04,0.03,0.035),vec3(0.11,0.07,0.06),smoothstep(1.0,0.2,abs(dx)));
      vec3 oralCol=mix(innerMouth,vec3(0.78,0.75,0.68),teethMask*0.58);
      float lipShadow=smoothstep(0.0,0.22,normY)*(1.0-smoothstep(0.78,1.0,normY));
      oralCol*=0.55+0.45*lipShadow;
      col.rgb=mix(col.rgb,oralCol,cavityBlend);
    }
    vec2 eL=(uv-vec2(0.378,0.422))*vec2(1.0,1.6);
    vec2 eR=(uv-vec2(0.622,0.422))*vec2(1.0,1.6);
    vec2 eThird=(uv-vec2(0.500,0.328))*vec2(1.4,1.4);
    float thirdEyeGlow=exp(-dot(eThird,eThird)*320.0)*(0.25+uEnergy*0.85);
    float eyeGlow=(exp(-dot(eL,eL)*220.0)+exp(-dot(eR,eR)*220.0))*uEnergy*0.50 + thirdEyeGlow;
    col.rgb+=vec3(1.0,0.82,0.25)*eyeGlow;
    if(uBlink>0.01){
      float lidH=0.032*uBlink;
      float inEyeL=step(abs(uv.x-0.378),0.054)*step(abs(uv.y-0.422),lidH);
      float inEyeR=step(abs(uv.x-0.622),0.054)*step(abs(uv.y-0.422),lidH);
      col.rgb=mix(col.rgb,vec3(0.09,0.10,0.13),clamp(inEyeL+inEyeR,0.0,1.0)*0.92);
    }
    float auraMask=smoothstep(0.28,0.52,length(vUv-vec2(0.5,0.46)));
    col.rgb+=vec3(1.0,0.78,0.20)*auraMask*uEnergy*0.20;
    gl_FragColor=col;
  }`;
  function mkShader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);return s;}
  prog=gl.createProgram();
  gl.attachShader(prog,mkShader(gl.VERTEX_SHADER,vsSrc));
  gl.attachShader(prog,mkShader(gl.FRAGMENT_SHADER,fsSrc));
  gl.linkProgram(prog);gl.useProgram(prog);
  const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
  const loc=gl.getAttribLocation(prog,"p");gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
  tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  uRot=gl.getUniformLocation(prog,"uRot");uJaw=gl.getUniformLocation(prog,"uJaw");uMouthY=gl.getUniformLocation(prog,"uMouthY");
  uSpread=gl.getUniformLocation(prog,"uSpread");uRound=gl.getUniformLocation(prog,"uRound");uSmile=gl.getUniformLocation(prog,"uSmile");
  uBrow=gl.getUniformLocation(prog,"uBrow");uBlink=gl.getUniformLocation(prog,"uBlink");uEnergy=gl.getUniformLocation(prog,"uEnergy");
}
let detectedMouthY=0.648,texReady=false;
const portrait=new Image();
portrait.onload=()=>{
  if(gl&&tex){
    gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,portrait);
    texReady=true;
  }
  try{
    const c2=document.createElement("canvas");c2.width=128;c2.height=128;
    const x2=c2.getContext("2d");x2.drawImage(portrait,0,0,128,128);
    const imgd=x2.getImageData(56,74,16,18).data;
    let bestRow=83,minLum=1e9;
    for(let r=0;r<18;r++){
      let lum=0;
      for(let col=0;col<16;col++){const i=(r*16+col)*4;lum+=imgd[i]+imgd[i+1]+imgd[i+2];}
      if(lum<minLum){minLum=lum;bestRow=74+r;}
    }
    detectedMouthY=(bestRow+0.5)/128.0;
  }catch(e){}
};
portrait.src="/avatar?v=53";
let lastRenderMs=0;
function renderLoop(nowMs){
  requestAnimationFrame(renderLoop);
  if(document.hidden)return;
  const minInterval=(speaking||listening)?16:95;
  if(nowMs-lastRenderMs<minInterval)return;
  lastRenderMs=nowMs;
  const sec=nowMs*0.001;curNod*=0.88;
  const exp=motor.expressiveness||1.0,art=motor.articulation_depth||1.05;
  if(listening&&analyser){
    const bins=new Uint8Array(analyser.frequencyBinCount);analyser.getByteFrequencyData(bins);
    let lowE=0,highE=0;
    for(let i=0;i<bins.length;i++){if(i<16)lowE+=bins[i];else highE+=bins[i];}
    const rms=(lowE+highE)/(bins.length*255),bright=highE/Math.max(1,lowE+highE);
    userMicLevel=rms;micStats.samples++;micStats.energySum+=rms;micStats.brightSum+=bright;
  }
  let targetJaw=0,targetSpread=0,targetRound=0,energy=0.10;
  if(speaking&&activeWord){
    const elapsed=nowMs-activeWord.start,idx=Math.floor(elapsed/activeWord.msPerVis);
    const pulse=Math.sin(((elapsed%activeWord.msPerVis)/activeWord.msPerVis)*Math.PI);
    const vis=activeWord.vis[Math.min(idx,activeWord.vis.length-1)];
    if(idx<activeWord.vis.length&&vis){targetJaw=vis.open*pulse*art;targetSpread=vis.spread*pulse;targetRound=vis.round*pulse;energy=0.25+targetJaw*0.75;}
  }else if(listening){energy=0.25+userMicLevel*1.8;targetJaw=0.02;curNod=Math.sin(sec*5.0)*userMicLevel*0.35;}
  curJaw+=(targetJaw-curJaw)*0.36;curSpread+=(targetSpread-curSpread)*0.32;curLipRound+=(targetRound-curLipRound)*0.32;
  curSmile+=((motor.smile_pull||0.20)+Math.sin(sec*1.7)*0.04*exp-curSmile)*0.08;
  curBrow+=((motor.brow_bias||0.08)+Math.cos(sec*2.3)*0.05*exp+(speaking?Math.sin(sec*4.1)*0.04:0)-curBrow)*0.08;
  const autoX=(speaking?Math.sin(sec*2.2)*0.34:Math.sin(sec*0.9)*0.20)*exp;
  const autoY=(speaking?Math.sin(sec*3.8)*0.20:(listening?0.18:Math.cos(sec*1.05)*0.14))*exp+curNod;
  curYaw+=(targetYaw+autoX-curYaw)*0.10;curPitch+=(targetPitch+autoY-curPitch)*0.10;
  if(nowMs>=nextBlinkMs){blinkAmt=1.0;nextBlinkMs=nowMs+2200+Math.random()*2400;}
  if(blinkAmt>0){blinkAmt=Math.max(0,blinkAmt-0.16);}
  if(gl&&texReady){
    gl.uniform2f(uRot,curYaw,curPitch);gl.uniform1f(uJaw,curJaw);gl.uniform1f(uMouthY,detectedMouthY);
    gl.uniform1f(uSpread,curSpread);gl.uniform1f(uRound,curLipRound);gl.uniform1f(uSmile,curSmile);
    gl.uniform1f(uBrow,curBrow);gl.uniform1f(uBlink,Math.sin(blinkAmt*Math.PI));gl.uniform1f(uEnergy,energy);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  }
  requestAnimationFrame(renderLoop);
}
requestAnimationFrame(renderLoop);
</script>
<div id="auren-chem-hud" style="position:fixed;bottom:8px;left:8px;right:8px;background:rgba(12,14,20,0.88);border:1px solid rgba(255,213,79,0.45);border-radius:12px;padding:8px 10px;font-family:monospace;font-size:10px;color:#f5edd6;z-index:9999;backdrop-filter:blur(6px);">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
    <span style="color:#ffd54f;font-weight:bold;">NEURO v8.2 // <span id="lif-hz" style="color:#80d8ff;">0.0 Hz</span></span>
    <span id="chem-mood" style="background:#1b5e20;color:#c8e6c9;padding:1px 6px;border-radius:99px;font-size:9px;">HOMEOSTATIC</span>
  </div>
  <div id="chem-bars" style="display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;"></div>
</div>
<script>
(function(){
  const palette = {
    dopamine: "#ffd54f", serotonin: "#81c784", glutamate: "#4fc3f7", gaba: "#9575cd",
    norepinephrine: "#ff8a65", acetylcholine: "#4db6ac", endorphins: "#f06292",
    oxytocin: "#ba68c8", adenosine: "#90a4ae", cortisol: "#e57373"
  };
  async function pollChem(){
    try {
      const r = await fetch("/api/v8/organism");
      const d = await r.json();
      if (!d.neurochemistry || !d.neurochemistry.chemicals) return;
      const moodEl = document.getElementById("chem-mood");
      if (moodEl) moodEl.textContent = (d.somatic_mood || "homeostatic").toUpperCase() + " | " + (d.battery_pct ?? 100) + "%";
      const hzEl = document.getElementById("lif-hz");
      if (hzEl && d.spiking_cortex) hzEl.textContent = (d.spiking_cortex.firing_rate_hz ?? 0) + " Hz (" + (d.spiking_cortex.dominant_band || "ALPHA").split("_")[0] + ")";
      const box = document.getElementById("chem-bars");
      if (!box) return;
      box.innerHTML = Object.entries(d.neurochemistry.chemicals).map(([k, v]) => {
        const pct = Math.round((Number(v) || 0) * 100);
        const col = palette[k] || "#ffd54f";
        return `<div><div style="display:flex;justify-content:space-between;"><span>${k.slice(0,5).toUpperCase()}</span><span>${pct}%</span></div><div style="height:4px;background:#262934;border-radius:2px;overflow:hidden;"><div style="width:${pct}%;height:100%;background:${col};"></div></div></div>`;
      }).join("");
    } catch(e) {}
  }
  pollChem();
  setInterval(pollChem, 2500);
})();
</script>
</body></html>"""
