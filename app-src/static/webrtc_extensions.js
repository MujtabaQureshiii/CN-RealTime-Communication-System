// CN project extension: authenticated Node.js signaling, P2P DataChannel, and WebRTC measurements.
let signalingSocket=null, signalingJoined=false, turnAvailable=false, forcedRelay=false, activeCallPeer=null;
let dataChannel=null, queuedIce=[], callStartedAt=null, iceStartedAt=null, statsTimer=null, previousBytes=null;
let currentMetrics={state:'Not in call'}; const experimentRows=[];
const appTraffic={sent:0,received:0,bytes:0,lastTransport:'Socket.IO'};
function formatAppBytes(n){return n<1024?`${n} B`:`${(n/1024).toFixed(1)} KB`;}
function recordAppActivity(direction,transport,size){
  const n=Math.max(0,Number(size)||0);
  appTraffic[direction]++;appTraffic.bytes+=n;appTraffic.lastTransport=transport;
  extInfo('lab_messagesSent',appTraffic.sent);
  extInfo('lab_messagesReceived',appTraffic.received);
  extInfo('lab_appBytes',formatAppBytes(appTraffic.bytes));
  extInfo('lab_transport',transport);
  const log=document.getElementById('labEventLog');
  if(log){
    const empty=log.querySelector('.lab-empty');if(empty)empty.remove();
    const line=document.createElement('div');line.className='lab-event';
    const badge=document.createElement('span');badge.className=direction==='sent'?'lab-out':'lab-in';badge.textContent=direction.toUpperCase();
    const info=document.createElement('span');info.textContent=`${transport} • ${n} bytes`;
    const at=document.createElement('time');at.textContent=new Date().toLocaleTimeString();
    line.append(badge,info,at);log.prepend(line);
    while(log.children.length>60)log.lastElementChild.remove();
  }
}
function clearExperimentLog(){
  const log=document.getElementById('labEventLog');if(log)log.innerHTML='<div class="lab-empty">Waiting for messaging activity…</div>';
}
function toggleExperimentLab(){
  const lab=document.getElementById('experimentLab'),btn=document.getElementById('labToggle');
  if(!lab || !btn)return;
  const minimized=lab.classList.toggle('collapsed');
  btn.textContent=minimized?'+':'−';
  btn.setAttribute('aria-expanded',String(!minimized));
  try{localStorage.setItem('cn_lab_collapsed',minimized?'1':'0');}catch(e){}
}
function restoreExperimentLab(){
  try{if(localStorage.getItem('cn_lab_collapsed')==='1')toggleExperimentLab();}catch(e){}
}
window.addEventListener('DOMContentLoaded',restoreExperimentLab);

const extInfo = (id,txt) => { const el=document.getElementById(id);if(el)el.textContent=txt; };
async function initializeNetworking(){
  try {
    const [configResponse,tokenResponse]=await Promise.all([fetch('/api/webrtc-config'),fetch('/api/signaling-token')]);
    if(!configResponse.ok||!tokenResponse.ok)throw new Error('Not authenticated');
    const options=await configResponse.json(), auth=await tokenResponse.json();
    config.iceServers=options.iceServers;turnAvailable=options.turnConfigured;
    extInfo('turnStatus',turnAvailable?'TURN configured':'Public STUN only: configure coturn');
    if(!turnAvailable)document.getElementById('relayOnly').disabled=true;
    const proto=location.protocol==='https:'?'wss:':'ws:';
    const url=window.CN_SIGNALING_URL || `${proto}//${location.hostname}:8765`;
    signalingSocket=new WebSocket(url);
    signalingSocket.onopen=()=>signalingSocket.send(JSON.stringify({type:'join',token:auth.token}));
    signalingSocket.onclose=()=>{signalingJoined=false;extInfo('signalingStatus','Disconnected — reload after restarting signaling server');};
    signalingSocket.onerror=()=>extInfo('signalingStatus','Signaling connection failed');
    signalingSocket.onmessage=async e=>{
      let msg;try{msg=JSON.parse(e.data);}catch{return;}
      if(msg.type==='joined'){signalingJoined=true;extInfo('signalingStatus','Connected to Node.js ws');return;}
      if(msg.type==='error'){extInfo('signalingStatus',msg.message);return;}
      if(msg.type==='unavailable'){alert(`${msg.to} is not connected to the signaling server.`);endCall();return;}
      if(msg.type==='offer'){await showIncomingCall(msg.from,msg.description);return;}
      if(msg.type==='answer'){await handleCallAnswer(msg.description);return;}
      if(msg.type==='candidate'){
        if(!peerConnection || !peerConnection.remoteDescription){queuedIce.push(msg.candidate);return;}
        try{await peerConnection.addIceCandidate(msg.candidate);}catch(err){console.warn('ICE candidate error',err);}
        return;
      }
      if(msg.type==='reject'||msg.type==='hangup'){endCall();return;}
    };
  }catch(e){extInfo('signalingStatus',`Initialization error: ${e.message}`);}
}
function sendSignal(type,to,data={}){
  if(!signalingJoined || !signalingSocket || signalingSocket.readyState!==WebSocket.OPEN){
    extInfo('signalingStatus','Node signaling not connected');return false;
  }
  signalingSocket.send(JSON.stringify({type,to,...data}));return true;
}
async function flushQueuedIce(){
  if(!peerConnection || !peerConnection.remoteDescription)return;
  const items=queuedIce.splice(0);
  for(const candidate of items){try{await peerConnection.addIceCandidate(candidate);}catch(e){console.warn(e);}}
}
function configurePeerExtension(isCaller){
  if(!peerConnection)return;
  activeCallPeer=selectedUser;
  previousBytes=null;iceStartedAt=performance.now();
  peerConnection.onicecandidate=e=>{if(e.candidate&&activeCallPeer)sendSignal('candidate',activeCallPeer,{candidate:e.candidate.toJSON()});};
  peerConnection.onicegatheringstatechange=()=>{
    if(peerConnection && peerConnection.iceGatheringState==='complete' && iceStartedAt!==null){
      currentMetrics.iceGatherMs=Math.round(performance.now()-iceStartedAt); updateMetrics();iceStartedAt=null;
    }
  };
  peerConnection.addEventListener('connectionstatechange',()=>{
    if(!peerConnection)return;
    currentMetrics.state=peerConnection.connectionState;
    if(peerConnection.connectionState==='connected'){
      if(callStartedAt!==null){currentMetrics.setupMs=Math.round(performance.now()-callStartedAt);callStartedAt=null;}
      startStats();
    }
    if(['closed','failed','disconnected'].includes(peerConnection.connectionState))stopStats();
    updateMetrics();
  });
  if(isCaller){
    const channel=peerConnection.createDataChannel('cn-text',{ordered:true});setupDataChannel(channel);
  }else{
    peerConnection.ondatachannel=e=>setupDataChannel(e.channel);
  }
}
function setupDataChannel(channel){
  dataChannel=channel;
  channel.onopen=()=>{extInfo('dataChannelStatus','Peer-to-peer DataChannel OPEN');extInfo('lab_transport','RTCDataChannel');};
  channel.onclose=()=>extInfo('dataChannelStatus','DataChannel closed');
  channel.onerror=()=>extInfo('dataChannelStatus','DataChannel error');
  channel.onmessage=e=>{
    try{const payload=JSON.parse(e.data);if(payload.type!=='text'||typeof payload.message!=='string')return;
      const text=payload.encrypted?decryptMessage(payload.message):payload.message;
      // Incoming text belongs to the current WebRTC peer; store even if another chat is open.
      const peer=activeCallPeer || selectedUser;
      if(peer){
        const recent=(chatHistories[peer]||[]).some(item=>item.type==='received' && item.text===text && Date.now()-item.at<3000);
        if(!recent)saveTextHistory(peer,text,'received',peer);
        if(!selectedUser)selectUser(peer);
        else if(peer===selectedUser)renderConversation(peer);
        else markUnread(peer);
      }
      recordAppActivity('received','RTCDataChannel',e.data.length);
      logPacket('DATACHANNEL','RECV',e.data,true);
    }catch(err){console.warn('Unrecognized DataChannel message',err);}
  };
}
function dataChannelSend(message){
  // Never send text to an active call peer if a different contact is selected.
  if(!dataChannel || dataChannel.readyState!=='open' || !activeCallPeer || selectedUser!==activeCallPeer)return false;
  const encrypted=encryptMessage(message);
  dataChannel.send(JSON.stringify({type:'text',message:encrypted,encrypted:true}));
  recordAppActivity('sent','RTCDataChannel',encrypted.length);
  fetch('/api/messages/datachannel',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({recipient:activeCallPeer||selectedUser,message:encrypted,encrypted:true})
  }).then(async r=>{if(!r.ok)throw Error('Could not store DataChannel history');
      const saved=await r.json();
      const peer=saved.recipient;
      const list=chatHistories[peer]||[];
      const item=[...list].reverse().find(x=>x.id==null && x.type==='sent' && x.text===message);
      if(item)item.id=saved.id;
  }).catch(err=>console.warn('DataChannel history could not be saved',err));
  logPacket('DATACHANNEL','SEND',encrypted,true);return true;
}
function updateMetrics(){
  for(const key of ['state','rttMs','jitterMs','lost','bitrateKbps','setupMs','iceGatherMs','path']){
    const value=currentMetrics[key]??'—';extInfo('metric_'+key,String(value));
  }
}
async function collectStats(){
  const pc=peerConnection;if(!pc || pc.connectionState==='closed')return;
  const report=await pc.getStats();let now=performance.now(),totalBytes=0,selectedPair=null,remoteInbound=null;
  report.forEach(item=>{
    if(item.type==='inbound-rtp' && item.kind==='audio'){
      currentMetrics.lost=item.packetsLost??'—';
      if(item.jitter!==undefined)currentMetrics.jitterMs=(item.jitter*1000).toFixed(1);
    }
    if(item.type==='remote-inbound-rtp'&&item.kind==='audio')remoteInbound=item;
    if(item.type==='outbound-rtp'&&item.kind==='audio')totalBytes+=item.bytesSent||0;
    if(item.type==='transport' && item.selectedCandidatePairId)selectedPair=report.get(item.selectedCandidatePairId);
  });
  if(!selectedPair) report.forEach(item=>{if(!selectedPair && item.type==='candidate-pair' && item.state==='succeeded' && item.nominated)selectedPair=item;});
  if(selectedPair){
    if(typeof selectedPair.currentRoundTripTime==='number')currentMetrics.rttMs=(selectedPair.currentRoundTripTime*1000).toFixed(1);
    const local=report.get(selectedPair.localCandidateId),remote=report.get(selectedPair.remoteCandidateId);
    if(local || remote)currentMetrics.path=(local?.candidateType==='relay'||remote?.candidateType==='relay')?'TURN relay':'Direct/STUN';
  }
  if(remoteInbound && typeof remoteInbound.roundTripTime==='number')currentMetrics.rttMs=(remoteInbound.roundTripTime*1000).toFixed(1);
  if(previousBytes && now>previousBytes.time)currentMetrics.bitrateKbps=((totalBytes-previousBytes.bytes)*8/(now-previousBytes.time)).toFixed(1);
  previousBytes={bytes:totalBytes,time:now};updateMetrics();
}
function startStats(){stopStats();statsTimer=setInterval(()=>collectStats().catch(console.warn),1000);collectStats().catch(console.warn);}
function stopStats(){if(statsTimer)clearInterval(statsTimer);statsTimer=null;}
function recordExperiment(){
  experimentRows.push({timestamp:new Date().toISOString(),mode:forcedRelay?'TURN forced':'Auto/direct',
    appSent:appTraffic.sent,appReceived:appTraffic.received,appBytes:appTraffic.bytes,
    lastTransport:appTraffic.lastTransport,...currentMetrics});
  extInfo('experimentCount',`${experimentRows.length} measurement(s) recorded`);
}
function exportExperiments(){
  if(!experimentRows.length)return alert('Record a measurement first.');
  const cols=['timestamp','mode','appSent','appReceived','appBytes','lastTransport','path','state','rttMs','jitterMs','lost','bitrateKbps','setupMs','iceGatherMs'];
  const rows=[cols.join(','),...experimentRows.map(r=>cols.map(k=>JSON.stringify(r[k]??'')).join(','))];
  const url=URL.createObjectURL(new Blob([rows.join('\n')],{type:'text/csv'}));
  const a=document.createElement('a');a.href=url;a.download='cn_webrtc_measurements.csv';a.click();URL.revokeObjectURL(url);
}
function setRelayMode(checkbox){
  if(!turnAvailable){checkbox.checked=false;return alert('Configure coturn first.');}
  if(peerConnection && peerConnection.connectionState!=='closed'){
    checkbox.checked=forcedRelay;return alert('End the active call before changing mode.');
  }
  forcedRelay=checkbox.checked;config.iceTransportPolicy=forcedRelay?'relay':'all';
  extInfo('modeStatus',forcedRelay?'Forced TURN relay':'Auto / direct preferred');
}
window.addEventListener('load',initializeNetworking);
