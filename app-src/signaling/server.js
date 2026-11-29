"use strict";
const http = require('node:http');
const {verifyToken} = require('./auth');
const {WebSocketServer, WebSocket} = require('ws');
const PORT = Number(process.env.SIGNALING_PORT || 8765);
const MAX_MESSAGE = 1024 * 1024;
function createSignalingServer(port=PORT) {
  const clients = new Map();  // username => Set of sockets
  const httpServer=http.createServer((req,res)=>{res.writeHead(200,{'content-type':'application/json'});res.end(JSON.stringify({service:'cn-signaling',status:'ok'}));});
  const wss=new WebSocketServer({server:httpServer,maxPayload:MAX_MESSAGE});
  function send(ws,obj){if(ws.readyState===WebSocket.OPEN) ws.send(JSON.stringify(obj));}
  wss.on('connection',ws=>{
    ws.isAlive=true;
    ws.on('pong',()=>{ws.isAlive=true;});
    ws.on('message',raw=>{
      let data;
      try { data=JSON.parse(raw.toString()); } catch {return send(ws,{type:'error',message:'Invalid JSON'});}
      if(!data || typeof data!=='object')return;
      if(data.type==='join'){
        if(ws.username)return;
        const username=verifyToken(data.token);
        if(!username){send(ws,{type:'error',message:'Authentication failed'});ws.close(1008);return;}
        ws.username=username;
        if(!clients.has(username))clients.set(username,new Set());
        clients.get(username).add(ws);
        send(ws,{type:'joined',username});return;
      }
      if(!ws.username)return send(ws,{type:'error',message:'Join first'});
      if(!['offer','answer','candidate','hangup','reject'].includes(data.type))return;
      if(typeof data.to!=='string' || data.to.length>250 || data.to===ws.username)return;
      const peers=clients.get(data.to);
      if(!peers || !peers.size)return send(ws,{type:'unavailable',to:data.to});
      const event={type:data.type,from:ws.username};
      if(data.type==='offer'||data.type==='answer'){
        if(!data.description || data.description.type!==data.type || typeof data.description.sdp!=='string')return;
        event.description=data.description;
      }
      if(data.type==='candidate'){
        if(!data.candidate || typeof data.candidate.candidate!=='string')return;
        event.candidate=data.candidate;
      }
      for(const peer of peers)send(peer,event);
    });
    ws.on('close',()=>{
      if(!ws.username)return;
      const set=clients.get(ws.username);
      if(set){set.delete(ws);if(!set.size)clients.delete(ws.username);}
    });
  });
  const heartbeat=setInterval(()=>{
    wss.clients.forEach(ws=>{if(!ws.isAlive)return ws.terminate();ws.isAlive=false;ws.ping();});
  },30000);
  wss.on('close',()=>clearInterval(heartbeat));
  httpServer.listen(port,'0.0.0.0',()=>console.log(`[CN] Node signaling listening on ${httpServer.address().port}`));
  return {httpServer,wss,clients,close:()=>new Promise(resolve=>{for(const ws of wss.clients)ws.terminate();wss.close(()=>httpServer.close(resolve));})};
}
if(require.main===module)createSignalingServer();
module.exports={verifyToken,createSignalingServer};
