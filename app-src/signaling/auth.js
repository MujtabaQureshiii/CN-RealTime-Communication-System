'use strict';
const crypto=require('node:crypto');
const SECRET = process.env.SIGNALING_SECRET || 'development-only-signaling-secret';
function verifyToken(token, now=Math.floor(Date.now()/1000)) {
  if (typeof token !== 'string') return null;
  const match = /^([^:]{1,250}):(\d+):([0-9a-f]{64})$/.exec(token);
  if (!match) return null;
  const [,username,stamp,signature]=match;
  const ts=Number(stamp);
  if (!Number.isSafeInteger(ts) || ts>now+60 || now-ts>300) return null;
  const expected=crypto.createHmac('sha256', SECRET).update(`${username}:${stamp}`).digest('hex');
  if (!crypto.timingSafeEqual(Buffer.from(expected),Buffer.from(signature))) return null;
  return username;
}
module.exports={verifyToken};
