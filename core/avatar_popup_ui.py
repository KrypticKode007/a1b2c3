AVATAR_POPUP_HTML = """<!doctype html><html><head><meta charset="utf-8">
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
.stage{position:relative;width:100%;aspect-ratio:1/1;border-radius:22px;overflow:hidden;background:#07080c}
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
.min-btn{position:absolute;top:10px;right:10px;z-index:5;background:rgba(16,14,10,.88);color:#ffd54f;border:1px solid #5c491e;width:26px;height:26px;border-radius:50%;padding:0;font-size:14px}
</style></head><body>
<div id="pod" class="pod">
  <button class="min-btn" onclick="toggleCollapse(event)" title="Pop In / Out">–</button>
  <div class="stage" onclick="if(document.getElementById('pod').classList.contains('collapsed'))toggleCollapse(event)">
    <canvas id="cv" width="512" height="512"></canvas>
  </div>
  <div class="status-row"><span><span class="dot"></span><span id="state-txt">MOTOR CORTEX ACTIVE</span></span><span id="emo-txt">SERENE</span></div>
  <div id="reply" class="reply">Tap Mic, Study, Vox, Screen, or talk below.</div>
  <div class="controls"><button id="micBtn" class="sec" onclick="toggleMic()">Mic</button><button class="sec" onclick="sendPrompt('Study human anatomy')" title="Study Anatomy">Study</button><button class="sec" onclick="cycleVoice()" title="Switch Voice">Vox</button><button id="scrBtn" class="sec" onclick="captureScreen()">Screen</button><input id="q" placeholder="Talk..." onkeydown="if(event.key==='Enter')sendPrompt()"><button onclick="sendPrompt()">Send</button></div>
</div>
<script>
const cv=document.getElementById("cv"),pod=document.getElementById("pod"),st=document.getElementById("state-txt"),emoEl=document.getElementById("emo-txt"),rep=document.getElementById("reply");
let speaking=false,listening=false,thinking=false,emotion="serene",blinkAmt=0,nextBlinkMs=performance.now()+2400,audioUnlocked=false;
let targetYaw=0,targetPitch=0,curYaw=0,curPitch=0,curJaw=0,curSpread=0,curSmile=0.18,curBrow=0.08,curNod=0;
let motor={smile_pull:0.18,brow_bias:0.08,expressiveness:1.0,pitch_offset:0.0,rate_offset:0.0};
let activeWord=null,cachedVoices=[],selectedVoiceIdx=-1,screenStream=null;

function loadVoices(){
  if(!("speechSynthesis" in window))return;
  const all=window.speechSynthesis.getVoices();
  const en=all.filter(v=>/en/i.test(v.lang));
  cachedVoices=en.length?en:all;
  if(selectedVoiceIdx<0&&cachedVoices.length){
    const fem=cachedVoices.findIndex(v=>/ava|samantha|victoria|aria|jenny|sonia|serena|female|woman|google uk english female/i.test(v.name)&&!/male|daniel|david|alex/i.test(v.name));
    selectedVoiceIdx=fem>=0?fem:0;
  }
}
if("speechSynthesis" in window){loadVoices();window.speechSynthesis.onvoiceschanged=loadVoices}
function cycleVoice(){
  loadVoices();
  if(!cachedVoices.length){rep.textContent="No TTS voices available.";return}
  selectedVoiceIdx=(selectedVoiceIdx+1)%cachedVoices.length;
  const v=cachedVoices[selectedVoiceIdx];
  rep.textContent="Voice switched to: "+v.name;
  speakEmotional("Hello, I have adjusted my vocal resonance.",emotion);
}
function syncState(){
  pod.className="pod"+(pod.classList.contains("collapsed")?" collapsed":"")+(speaking?" speaking":listening?" listening":"");
  st.textContent=speaking?"SPEAKING (1ms RIG)":listening?"LISTENING":thinking?"REFLECTING...":"MOTOR CORTEX ACTIVE";
  emoEl.textContent=emotion.toUpperCase();
}
function toggleCollapse(e){e.stopPropagation();pod.classList.toggle("collapsed");document.querySelector(".min-btn").textContent=pod.classList.contains("collapsed")?"+":"–"}
function unlockAudio(){if(audioUnlocked||!("speechSynthesis" in window))return;const u=new SpeechSynthesisUtterance("");window.speechSynthesis.speak(u);audioUnlocked=true}
cv.addEventListener("pointermove",(e)=>{const r=cv.getBoundingClientRect();targetYaw=((e.clientX-r.left)/r.width-0.5)*1.25;targetPitch=((e.clientY-r.top)/r.height-0.5)*1.05});
cv.addEventListener("pointerleave",()=>{targetYaw=0;targetPitch=0});
function wordToSyllables(word){
  const clean=word.toLowerCase().replace(/[^a-z]/g,"");
  if(!clean)return [];
  const groups=clean.match(/[aeiouy]+|[^aeiouy]+/g)||[clean];
  return groups.map(g=>{
    if(/[ou]/.test(g))return {open:0.95,spread:-0.35};
    if(/[a]/.test(g))return {open:1.0,spread:0.15};
    if(/[ei]/.test(g))return {open:0.62,spread:0.45};
    if(/^[mbpfvw]/.test(g))return {open:0.04,spread:-0.1};
    return {open:0.28,spread:0.05};
  });
}
function scheduleWordLipSync(word,rate){
  const syls=wordToSyllables(word);
  if(!syls.length)return;
  const msPerSyl=Math.max(52,Math.min(145,(90/Math.max(0.65,rate))));
  activeWord={syls,start:performance.now(),msPerSyl};
}
function speakEmotional(text,emo){
  emotion=emo||"serene";syncState();
  if(!("speechSynthesis" in window)||!text)return;
  loadVoices();window.speechSynthesis.cancel();activeWord=null;
  const voice=cachedVoices[selectedVoiceIdx]||null;
  const phrases=text.match(/[^.!?,;:—]+[.!?,;:—]*/g)||[text];
  const baseP=1.06+(motor.pitch_offset||0);
  const baseR=0.94+(motor.rate_offset||0);
  const swing=0.11*(motor.expressiveness||1.0);
  let idx=0,boundaryFired=false,fallbackTimer=null;
  function clearFallback(){if(fallbackTimer){clearInterval(fallbackTimer);fallbackTimer=null}}
  function speakNextPhrase(){
    clearFallback();
    if(idx>=phrases.length){speaking=false;activeWord=null;syncState();return}
    const part=phrases[idx++].trim();
    if(!part){speakNextPhrase();return}
    const u=new SpeechSynthesisUtterance(part);
    if(voice)u.voice=voice;
    const isQ=part.endsWith("?"),isEx=part.endsWith("!"),isPause=/[,;:—]$/.test(part);
    const wave=Math.sin(idx*2.1)*swing;
    const rate=Math.max(0.72,Math.min(1.32,baseR+(isEx?0.06:(isPause?-0.04:0))+(idx%2===0?0.03:-0.03)));
    const pitch=Math.max(0.65,Math.min(1.60,baseP+wave+(isQ?0.18:(isEx?0.10:(isPause?0.05:-0.04)))));
    u.rate=rate;u.pitch=pitch;
    u.onstart=()=>{
      if(!speaking){speaking=true;thinking=false;syncState()}
      curNod=isQ?0.22:0.14;
      const words=part.split(/\s+/).filter(Boolean);
      let wi=0;if(words.length)scheduleWordLipSync(words[0],rate);
      fallbackTimer=setInterval(()=>{if(boundaryFired)return;wi++;if(wi<words.length)scheduleWordLipSync(words[wi],rate)},Math.max(155,(60000/(155*rate))));
    };
    u.onboundary=(e)=>{if(e.name==="word"||typeof e.charIndex==="number"){boundaryFired=true;const m=part.slice(e.charIndex).match(/^[^\s.!?,;:—]+/);if(m)scheduleWordLipSync(m[0],rate)}};
    u.onend=()=>{clearFallback();activeWord=null;setTimeout(speakNextPhrase,isPause?70:155)};
    u.onerror=()=>{clearFallback();speaking=false;activeWord=null;syncState()};
    window.speechSynthesis.speak(u);
  }
  speakNextPhrase();
}
async function captureScreen(){
  unlockAudio();
  if(!navigator.mediaDevices||!navigator.mediaDevices.getDisplayMedia){rep.textContent="Screen share requires Chrome on Android/Desktop.";return}
  try{
    if(!screenStream){screenStream=await navigator.mediaDevices.getDisplayMedia({video:true});document.getElementById("scrBtn").classList.add("on");screenStream.getVideoTracks()[0].onended=()=>{screenStream=null;document.getElementById("scrBtn").classList.remove("on")}}
    const vid=document.createElement("video");vid.srcObject=screenStream;await vid.play();
    const sc=document.createElement("canvas");sc.width=640;sc.height=Math.round(640*(vid.videoHeight/Math.max(1,vid.videoWidth)));
    sc.getContext("2d").drawImage(vid,0,0,sc.width,sc.height);
    thinking=true;syncState();
    const r=await fetch("/api/see-screen",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image_b64:sc.toDataURL("image/jpeg",0.7)})});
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
    if(d.motor)motor=Object.assign(motor,d.motor);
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
uniform float uSpread;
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
  vec2 uv=vUv-uRot*depth*0.05;
  uv=(uv-0.5)*(0.965-uEnergy*0.01)+0.5;
  float browZone=exp(-pow((uv.y-0.365)*26.0,2.0))*smoothstep(0.52,0.32,abs(uv.x-0.5));
  uv.y+=uBrow*0.014*browZone;
  float cornerDist=abs(abs(uv.x-0.5)-0.058);
  float cornerMask=exp(-cornerDist*cornerDist*950.0)*exp(-pow((uv.y-0.618)*28.0,2.0));
  uv.y+=uSmile*0.015*cornerMask;
  float mouthY=0.618;
  float halfW=0.062*(1.0+uSpread*0.22);
  float dx=(uv.x-0.5)/halfW;
  float lipProfile=clamp(1.0-dx*dx,0.0,1.0);
  lipProfile=lipProfile*lipProfile*(3.0-2.0*lipProfile);
  float dy=uv.y-mouthY;
  float openHalf=uJaw*0.015*lipProfile;
  float inMouth=0.0;
  if(uJaw>0.01 && abs(dx)<1.05){
    float lipZoneY=exp(-dy*dy*2400.0)*exp(-dx*dx*1.4);
    uv.x-=(uv.x-0.5)*uSpread*0.14*lipZoneY;
    if(abs(dy)<openHalf){inMouth=1.0;}
    else if(dy>=openHalf){uv.y-=openHalf*exp(-(dy-openHalf)*24.0)*exp(-dx*dx*1.1);}
    else{uv.y+=openHalf*0.32*exp((dy+openHalf)*42.0)*exp(-dx*dx*1.5);}
  }
  vec4 col=texture2D(uTex,clamp(uv,0.002,0.998));
  if(inMouth>0.5){
    float edgeShade=smoothstep(0.0,openHalf,abs(dy));
    float centerWarmth=clamp(1.0-abs(dx)*1.2,0.0,1.0);
    vec3 cavity=mix(vec3(0.025,0.028,0.038),vec3(0.14,0.10,0.04),centerWarmth*0.45);
    col.rgb=mix(cavity,col.rgb*0.35,edgeShade*0.65);
  }
  vec2 eL=(uv-vec2(0.378,0.422))*vec2(1.0,1.6);
  vec2 eR=(uv-vec2(0.622,0.422))*vec2(1.0,1.6);
  float eyeGlow=(exp(-dot(eL,eL)*220.0)+exp(-dot(eR,eR)*220.0))*uEnergy*0.55;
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
const uRot=gl.getUniformLocation(prog,"uRot"),uJaw=gl.getUniformLocation(prog,"uJaw"),uSpread=gl.getUniformLocation(prog,"uSpread"),uSmile=gl.getUniformLocation(prog,"uSmile"),uBrow=gl.getUniformLocation(prog,"uBrow"),uBlink=gl.getUniformLocation(prog,"uBlink"),uEnergy=gl.getUniformLocation(prog,"uEnergy");
function renderLoop(nowMs){
  const sec=nowMs*0.001;curNod*=0.88;
  const exp=motor.expressiveness||1.0;
  let targetJaw=0,targetSpread=0,energy=0.10;
  if(speaking&&activeWord){
    const elapsed=nowMs-activeWord.start;
    const idx=Math.floor(elapsed/activeWord.msPerSyl);
    const localPhase=(elapsed%activeWord.msPerSyl)/activeWord.msPerSyl;
    const pulse=Math.sin(localPhase*Math.PI);
    const syl=activeWord.syls[Math.min(idx,activeWord.syls.length-1)];
    if(idx<activeWord.syls.length&&syl){targetJaw=syl.open*pulse*exp;targetSpread=syl.spread*pulse;energy=0.25+targetJaw*0.75}
  }else if(listening){energy=0.32;targetJaw=0.03}
  curJaw+=(targetJaw-curJaw)*0.42;
  curSpread+=(targetSpread-curSpread)*0.35;
  const microSmile=(motor.smile_pull||0.18)+Math.sin(sec*1.7)*0.04*exp;
  const microBrow=(motor.brow_bias||0.08)+Math.cos(sec*2.3)*0.05*exp+(speaking?Math.sin(sec*4.1)*0.04:0);
  curSmile+=(microSmile-curSmile)*0.08;
  curBrow+=(microBrow-curBrow)*0.08;
  const autoX=(speaking?Math.sin(sec*2.4)*0.38:Math.sin(sec*0.9)*0.22)*exp;
  const autoY=(speaking?Math.sin(sec*4.2)*0.22:(listening?0.20:Math.cos(sec*1.05)*0.15))*exp+curNod;
  curYaw+=(targetYaw+autoX-curYaw)*0.10;
  curPitch+=(targetPitch+autoY-curPitch)*0.10;
  if(nowMs>=nextBlinkMs){blinkAmt=1.0;nextBlinkMs=nowMs+2200+Math.random()*2400}
  if(blinkAmt>0){blinkAmt=Math.max(0,blinkAmt-0.16)}
  gl.uniform2f(uRot,curYaw,curPitch);
  gl.uniform1f(uJaw,curJaw);
  gl.uniform1f(uSpread,curSpread);
  gl.uniform1f(uSmile,curSmile);
  gl.uniform1f(uBrow,curBrow);
  gl.uniform1f(uBlink,Math.sin(blinkAmt*Math.PI));
  gl.uniform1f(uEnergy,energy);
  gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  requestAnimationFrame(renderLoop);
}
requestAnimationFrame(renderLoop);
</script></body></html>"""
