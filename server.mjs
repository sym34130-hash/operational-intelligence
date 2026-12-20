import http from 'node:http';
import {randomBytes,createHmac,createHash,timingSafeEqual} from 'node:crypto';
import {readFileSync,createReadStream,statSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join,dirname} from 'node:path';
const ROOT=dirname(fileURLToPath(import.meta.url)),SITE=join(ROOT,'site');
const ASSETS=new Map(Object.entries({'/':'index.html','/login':'login.html','/factu/':'factu/index.html','/driver/':'driver/index.html','/session_cache.js':'session_cache.js','/portal.js':'portal.js','/factu/worker.js':'factu/worker.js','/factu/session.js':'factu/session.js','/factu/factu_import.py':'factu/factu_import.py','/factu/factu_views.py':'factu/factu_views.py','/factu/browser_engine.py':'factu/browser_engine.py'}));
ASSETS.set('/layout.js','layout.js');
ASSETS.set('/daily.js','daily.js');
ASSETS.set('/liv/','liv/index.html');
for(const n of ["dashboard.js","group_reference.py","fast_sparse.py","pyxlsb/__init__.py","pyxlsb/biff12.py","pyxlsb/handlers.py","pyxlsb/reader.py","pyxlsb/stringtable.py","pyxlsb/workbook.py","pyxlsb/worksheet.py","qualifications.py","raw_rules.py","session.js","site2f.py","source_headers.json","structural.py","worker.js"])ASSETS.set('/liv/'+n,'liv/'+n);
for(const n of ['pyodide.js','pyodide.mjs','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json','manifest.json'])ASSETS.set('/runtime/'+n,'runtime/'+n);
const digest=s=>createHash('sha256').update(s).digest();
const equal=(a,b)=>a.length===b.length&&timingSafeEqual(a,b);
const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const mime={html:'text/html; charset=utf-8',js:'application/javascript; charset=utf-8',mjs:'application/javascript; charset=utf-8',py:'text/plain; charset=utf-8',wasm:'application/wasm',zip:'application/zip',json:'application/json; charset=utf-8'};
const cookieName='__Host-oi_session';
export function createServer({password,origin,contact='',now=()=>Date.now(),requireRuntime=true}){
 if(typeof password!=='string'||!password.length)throw Error('OI_SHARED_PASSWORD requis');
 const url=new URL(origin);if(url.protocol!=='https:'||url.origin!==origin)throw Error('Origine HTTPS requise');
 if(requireRuntime){for(const [route,path] of ASSETS)if(route.startsWith('/runtime/')&&!existsSync(join(SITE,path)))throw Error('Runtime local incomplet : npm run build');}
 const signing=randomBytes(32),passwordDigest=digest(password),sessions=new Map();let failures=[];
 const ttl=12*60*60*1000;
 function clean(){let t=now();for(const [id,{exp}] of sessions)if(exp<=t)sessions.delete(id);failures=failures.filter(x=>x>t-60000);}
 function signature(payload){return createHmac('sha256',signing).update(payload).digest('base64url')}
 function valid(req){clean();let raw=(req.headers.cookie||'').split(';').map(x=>x.trim()).find(x=>x.startsWith(cookieName+'='))?.slice(cookieName.length+1);if(!raw||raw.length>180)return null;let [id,exp,sig,...extra]=raw.split('.');if(extra.length||!id||!/^\d+$/.test(exp||'')||!sig||!equal(Buffer.from(sig),Buffer.from(signature(id+'.'+exp))))return null;return sessions.get(id)?.exp===Number(exp)&&Number(exp)>now()?id:null;}
 const security={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Strict-Transport-Security':'max-age=31536000','Permissions-Policy':'camera=(), microphone=(), geolocation=()'};
 function send(req,res,status,data,extra={}){const body=Buffer.isBuffer(data)?data:Buffer.from(typeof data==='string'?data:JSON.stringify(data));res.writeHead(status,{...security,'Content-Type':'application/json; charset=utf-8','Content-Length':body.length,...extra});res.end(req.method==='HEAD'?undefined:body);}
 function postOK(req){return req.headers.origin===origin&&req.headers['x-oi-request']==='1';}
 function readBody(req){return new Promise((resolve,reject)=>{let total=0,chunks=[];const limit=4096;if(Number(req.headers['content-length']||0)>limit){req.resume();return reject(Error('size'))}req.on('data',c=>{total+=c.length;if(total>limit){chunks=[];reject(Error('size'))}else chunks.push(c)});req.on('end',()=>{if(total<=limit)resolve(Buffer.concat(chunks).toString('utf8'))});req.on('error',reject);});}
 function serve(req,res,route){let rel=ASSETS.get(route);if(!rel)return send(req,res,404,{error:'Introuvable'});let path=join(SITE,rel);if(!existsSync(path))return send(req,res,503,{error:'Runtime indisponible'});let type=mime[rel.split('.').at(-1)]||'application/octet-stream';
  if(rel.endsWith('.html')){let html=readFileSync(path,'utf8');if(route==='/driver/')html=html.replace('__OI_CONTACT_SIGNATURE__',contact?'Contact : '+esc(contact):'Contact opérationnel');
   let scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>"'sha256-"+createHash('sha256').update(m[1]).digest('base64')+"'").join(' ');
   let csp=route==='/driver/'?"default-src 'none'; script-src "+scripts+"; script-src-attr 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'":`default-src 'none'; script-src 'self' ${scripts}; script-src-attr 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`;
   return send(req,res,200,html,{'Content-Type':type,'Content-Security-Policy':csp});}
  // CSP on the worker's own response allows WebAssembly, not arbitrary remote origins.
  const csp=(route==='/factu/worker.js'||route==='/liv/worker.js')?"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; worker-src 'self'; object-src 'none'":undefined;
  const n=statSync(path).size;res.writeHead(200,{...security,...(route.startsWith('/runtime/')?{'Cache-Control':'private, max-age=3600'}:{}),'Content-Type':type,'Content-Length':n,...(csp?{'Content-Security-Policy':csp}:{})});if(req.method==='HEAD')return res.end();let stream=createReadStream(path);stream.on('error',()=>res.destroy());res.on('close',()=>stream.destroy());stream.pipe(res);
 }
 const server=http.createServer({maxHeaderSize:8192,requestTimeout:15000,headersTimeout:10000},async(req,res)=>{try{
  const path=new URL(req.url,origin).pathname;
  if(path==='/healthz'&&['GET','HEAD'].includes(req.method))return send(req,res,200,{status:'ok'});
  if(req.headers.host!==url.host)return send(req,res,421,{error:'Hôte interdit'});
  const id=valid(req);
  if(req.method==='POST'){
   if(!postOK(req))return send(req,res,403,{error:'Origine interdite'});
   if(path==='/api/login'){
    clean();if(failures.length>=12)return send(req,res,429,{error:'Trop de tentatives. Réessayer dans une minute.'},{'Retry-After':'60'});
    if(!/^application\/json(?:;|$)/i.test(req.headers['content-type']||''))return send(req,res,415,{error:'Format invalide'});
    let body;try{body=JSON.parse(await readBody(req))}catch{return send(req,res,400,{error:'Connexion invalide'})}
    if(failures.length>=12)return send(req,res,429,{error:'Trop de tentatives. Réessayer dans une minute.'},{'Retry-After':'60'});
    if(typeof body?.password!=='string'||!equal(digest(body.password),passwordDigest)){failures.push(now());return send(req,res,401,{error:'Mot de passe incorrect'})}
    if(id)sessions.delete(id);if(sessions.size>=500)return send(req,res,503,{error:'Capacité de sessions atteinte. Réessayer.'});let nonce=randomBytes(24).toString('base64url'),exp=now()+ttl,payload=nonce+'.'+exp;sessions.set(nonce,{exp,scope:randomBytes(16).toString('hex')});return send(req,res,200,{ok:true},{'Set-Cookie':`${cookieName}=${payload}.${signature(payload)}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=${ttl/1000}`});
   }
   if(path==='/api/logout'){
    // A late logout must also remove client-side copies, even after expiry.
    if(id)sessions.delete(id);
    return send(req,res,id?200:401,id?{ok:true}:{error:'Session expirée'},{'Set-Cookie':`${cookieName}=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0`,'Clear-Site-Data':'"cache", "cookies", "storage"'});}
   return send(req,res,405,{error:'Aucun import ni enregistrement serveur autorisé'});
  }
  if(!['GET','HEAD'].includes(req.method))return send(req,res,405,{error:'Méthode interdite'});
  // This public-to-the-tab identifier binds temporary files to a login.
  // It is independent of the authentication cookie and cannot authorize a request.
  if(path==='/api/session'){
   const current=id&&sessions.get(id), remainingMs=current?current.exp-now():0;
   if(remainingMs<=0)return send(req,res,401,{error:'Connexion requise'});
   return send(req,res,200,{scope:current.scope,remainingMs});
  }
  if(path==='/login')return id?send(req,res,303,'',{'Location':'/'}):serve(req,res,path);
  if(!id)return ['/', '/factu/', '/driver/', '/liv/', '/liv'].includes(path)?send(req,res,303,'',{'Location':'/login'}):send(req,res,401,{error:'Connexion requise'});
  if(path==='/factu'||path==='/driver'||path==='/liv')return send(req,res,303,'',{'Location':path+'/'});
  return serve(req,res,path);
 }catch{if(!res.headersSent)send(req,res,500,{error:'Service temporairement indisponible'});else res.destroy()}});
 server.maxConnections=128;return server;
}
if(process.argv[1]&&fileURLToPath(import.meta.url)===process.argv[1]){
 const host=process.env.RENDER_EXTERNAL_HOSTNAME||process.env.OI_HOST;
 if(!host||!process.env.OI_SHARED_PASSWORD)throw Error('Hôte HTTPS et mot de passe serveur requis');
 const app=createServer({password:process.env.OI_SHARED_PASSWORD,origin:'https://'+host,contact:process.env.OI_CONTACT_EMAIL||''});app.listen(Number(process.env.PORT||10000),'0.0.0.0',()=>console.log('Operational Intelligence · service actif, aucun stockage BDD serveur.'));
}
