const test=require('node:test');const assert=require('node:assert/strict');const crypto=require('node:crypto');const {verifyToken}=require('./auth');
function token(user,ts){const msg=`${user}:${ts}`;return `${msg}:${crypto.createHmac('sha256',process.env.SIGNALING_SECRET||'development-only-signaling-secret').update(msg).digest('hex')}`;}
test('signaling accepts freshly signed tokens',()=>{assert.equal(verifyToken(token('mujtaba',1000),1100),'mujtaba');});
test('signaling rejects expired, forged and future tokens',()=>{assert.equal(verifyToken(token('mujtaba',1000),1400),null);assert.equal(verifyToken(token('mujtaba',2000),1000),null);assert.equal(verifyToken(token('mujtaba',1000).replace('mujtaba','attacker'),1100),null);});
