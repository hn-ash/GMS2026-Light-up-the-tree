const $ = id => document.getElementById(id);
const names = {background:'No gesture',open_palm:'Open palm',peace:'Peace sign',thumbs_up:'Thumbs up',fist:'Fist'};
let capturing = false, cameraReady = false;
function notice(message) { $('notice').textContent = message; $('notice').hidden = !message; }
async function request(path, body) {
  const response = await fetch(path, body === undefined ? {cache:'no-store'} : {
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Check the values and try again.');
  return data;
}
async function action(path, body) {
  try { notice(''); await request(path, body); await refresh(); }
  catch (e) { notice(e.message); }
}
function badge(id, name, status) {
  $(id).textContent = `${name} · ${status.ready ? 'ready' : 'not ready'}`;
  $(id).className = status.ready ? 'ready' : 'waiting';
  $(id).title = status.error || '';
}
async function refresh() {
  try {
    const s = await request('/api/status');
    cameraReady = s.camera.ready;
    badge('camera-status','Camera',s.camera); badge('model-status','Model',s.model); badge('hardware-status','Tree',s.hardware);
    $('mode-badge').textContent = s.control.sequence_active ? 'SEQUENCE' :
      s.control.awaiting_neutral ? 'LOWER HAND' :
      s.control.mode === 'manual' ? 'LIGHT TEST' : s.control.mode.toUpperCase();
    $('live').disabled = !(s.camera.ready && s.model.ready && s.hardware.ready) || s.control.mode === 'live';
    $('live').title = s.model.error || s.hardware.error || s.camera.error || '';
    $('capture').disabled = capturing || !s.camera.ready;
    $('camera-message').hidden = s.camera.ready;
    $('camera').hidden = !s.camera.ready;
    $('camera-message').textContent = s.camera.error || 'Waiting for your camera';
    if (!s.camera.ready) $('camera').removeAttribute('src');
    const prediction = s.prediction;
    if (s.control.sequence_active) {
      $('prediction').textContent = `Sequence playing · ${s.control.sequence_remaining}s`;
      $('confidence').textContent = 'Gesture detection paused';
    } else if (s.control.awaiting_neutral) {
      $('prediction').textContent = 'Lower your hand to play again.';
      $('confidence').textContent = 'Waiting for “No gesture”';
    } else if (s.control.mode === 'live' && prediction && prediction.age_ms < 1500) {
      const [label, score] = Object.entries(prediction.scores).sort((a,b)=>b[1]-a[1])[0];
      $('prediction').textContent = names[label] || label;
      $('confidence').textContent = `${Math.round(score*100)}% · ${prediction.latency_ms} ms`;
    } else {
      $('prediction').textContent = s.control.mode === 'manual' ? 'Testing lights directly.' : s.control.mode === 'live' ? 'Waiting for a fresh prediction.' : 'Ready when you are.';
      $('confidence').textContent = '';
    }
    $('counts').replaceChildren(...Object.keys(names).map(label=>{
      const tr = document.createElement('tr');
      [names[label],s.counts.training[label],s.counts.testing[label]].forEach(value=>{
        const td=document.createElement('td'); td.textContent=value; tr.append(td);
      }); return tr;
    }));
  } catch(e) {
    cameraReady=false;
    $('live').disabled=true; $('capture').disabled=true;
    notice('Connection to the tree was lost. '+e.message);
  }
}
function tab(name) {
  for(const n of ['lights','capture']) {
    $(`tab-${n}`).setAttribute('aria-selected',n===name);
    $(`${n}-panel`).hidden=n!==name;
  }
}
$('tab-lights').onclick=()=>tab('lights'); $('tab-capture').onclick=()=>tab('capture');
document.querySelectorAll('[data-pattern]').forEach(b=>b.onclick=()=>action('/api/manual',{pattern:Number(b.dataset.pattern)}));
$('live').onclick=()=>action('/api/live',{enabled:true});
$('stop').onclick=()=>action('/api/manual',{pattern:0});
$('cancel-capture').onclick=()=>{capturing=false;};
$('capture').onclick=async()=>{
  capturing=true; notice(''); $('capture').disabled=true; $('cancel-capture').disabled=false;
  const body={label:$('label').value,split:$('split').value,session:$('session').value.trim()};
  let saved=0;
  try {
    await request('/api/live',{enabled:false});
    for(let i=3;i>0 && capturing;i--) { $('capture-progress').textContent=`Get ready: ${i}…`; await new Promise(r=>setTimeout(r,1000)); }
    while(capturing && saved<30) {
      await request('/api/capture',body); saved++;
      $('capture-progress').textContent=`${saved}/30 photos saved. Move your hand slightly.`;
      await new Promise(r=>setTimeout(r,600));
    }
  } catch(e) { notice(e.message); }
  finally {capturing=false; $('cancel-capture').disabled=true; $('capture-progress').textContent=`${saved} photos saved for ${names[body.label]}.`; await refresh();}
};
async function pollStatus(){await refresh();setTimeout(pollStatus,1000);}
async function pollFrame(){
  if(cameraReady) {
    try {
      const response=await fetch('/api/frame.jpg',{cache:'no-store'});
      if(response.ok) {
        const url=URL.createObjectURL(await response.blob());
        const old=$('camera').dataset.blob;
        $('camera').src=url; $('camera').dataset.blob=url;
        if(old) URL.revokeObjectURL(old);
      }
    } catch(_) { /* Status polling reports connectivity errors. */ }
  }
  setTimeout(pollFrame,180);
}
// Browser camera: the webcam is on this laptop, so stream JPEG frames to UNO Q.
let stream = null, sending = false;
async function sendFrames() {
  const video = $('source'), canvas = $('grab');
  while (stream) {
    const started = performance.now();
    try {
      if (video.videoWidth) {
        canvas.width = video.videoWidth; canvas.height = video.videoHeight;
        canvas.getContext('2d').drawImage(video, 0, 0); // unmirrored, like a board camera
        const blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', 0.85));
        const bytes = new Uint8Array(await blob.arrayBuffer());
        let binary = ''; for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
        await request('/api/camera', {image: btoa(binary)});
      }
    } catch (e) { notice('Camera upload failed: ' + e.message); }
    await new Promise(r => setTimeout(r, Math.max(0, 120 - (performance.now() - started))));
  }
}
// Once frames flow and the model and tree are ready, follow gestures without another click.
async function startRecognitionWhenReady() {
  for (let i = 0; i < 20 && stream; i++) {
    await new Promise(r => setTimeout(r, 500));
    try {
      const s = await request('/api/status');
      if (s.control.mode === 'live') return;
      if (s.camera.ready && s.model.ready && s.hardware.ready) { await request('/api/live', {enabled: true}); await refresh(); return; }
    } catch (_) { /* retry */ }
  }
}
$('webcam').onclick = async () => {
  if (stream) {
    stream.getTracks().forEach(t => t.stop()); stream = null;
    $('webcam').textContent = "Use this laptop's camera"; return;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    notice('The browser blocks camera access on this address. Open http://localhost:7000 through the SSH tunnel instead of the board IP.'); return;
  }
  try {
    notice('');
    stream = await navigator.mediaDevices.getUserMedia({video: {width: {ideal: 640}, height: {ideal: 480}}, audio: false});
    $('source').srcObject = stream; await $('source').play();
    $('webcam').textContent = 'Stop laptop camera';
    clearLog(); // a fresh camera session starts with a fresh log
    sendFrames();
    startRecognitionWhenReady();
  } catch (e) { stream = null; notice('Could not open the camera: ' + e.message); }
};
// --- Temporary debug log (remove with #debug-card, /api/debug-log and Runtime._note) ---
let lastLogId = 0;
const pct = v => Math.round(v * 100) + '%';
let logSession = null;
function clearLog() { $('debug-log').textContent = ''; $('debug-count').textContent = ''; }
function logLine(e) {
  const d = new Date(e.ts * 1000);
  e = {...e, time: d.toLocaleTimeString('en-GB') + '.' + String(d.getMilliseconds()).padStart(3, '0')};
  if (e.message) return `${e.time}  ! ${e.message}`;
  const seen = e.raw.length
    ? e.raw.map(b => `${b.label}→${b.gesture} ${pct(b.value)} @(${b.x},${b.y} ${b.w}x${b.h})`).join(' | ')
    : 'nothing detected';
  const [top, score] = Object.entries(e.scores).sort((a, b) => b[1] - a[1])[0];
  const all = Object.entries(e.scores).map(([k, v]) => `${k} ${pct(v)}`).join(', ');
  return `${e.time}  ${e.live ? 'LIVE' : 'idle'}  top: ${top} ${pct(score)}  ${e.latency}ms  frame ${e.size.join('x')}\n    saw: ${seen}\n    scores: ${all}`;
}
async function pollLog() {
  try {
    const {session, entries} = await request('/api/debug-log');
    if (session !== logSession) { logSession = session; lastLogId = 0; clearLog(); } // new app session
    const fresh = entries.filter(e => e.id > lastLogId);
    if (fresh.length) {
      const box = $('debug-log'), atEnd = box.scrollHeight - box.scrollTop - box.clientHeight < 40;
      lastLogId = fresh[fresh.length - 1].id;
      box.textContent += fresh.map(logLine).join('\n') + '\n';
      const lines = box.textContent.split('\n'); if (lines.length > 400) box.textContent = lines.slice(-400).join('\n');
      if (atEnd) box.scrollTop = box.scrollHeight;
      $('debug-count').textContent = `#${lastLogId}`;
    }
  } catch (_) { /* status polling reports connectivity errors */ }
  setTimeout(pollLog, 500);
}
pollLog();
pollStatus(); pollFrame();
