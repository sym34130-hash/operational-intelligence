import https from 'node:https';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createServer} from './server.mjs';
const tmp=process.env.OI_E2E_TMP,password=process.env.OI_E2E_PASSWORD;
if(!tmp||!password)throw Error('Test only');
const tls=https.createServer({key:readFileSync(join(tmp,'key.pem')),cert:readFileSync(join(tmp,'cert.pem'))});
tls.listen(0,'127.0.0.1',()=>{const origin='https://localhost:'+tls.address().port;const app=createServer({password,origin});tls.on('request',(req,res)=>app.emit('request',req,res));console.log(origin)});
