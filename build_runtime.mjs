import {readFile,mkdir,copyFile,writeFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {join,dirname} from 'node:path';
const root=dirname(fileURLToPath(import.meta.url)),source=join(root,'node_modules/pyodide'),target=join(root,'site/runtime');
const pkg=JSON.parse(await readFile(join(source,'package.json'),'utf8'));
if(pkg.version!=='0.27.7')throw Error('Version runtime non conforme');
await mkdir(target,{recursive:true});
const files=['pyodide.js','pyodide.mjs','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'];
for(const name of await readdir(source))if(/^license(?:\.|$)/i.test(name))files.push(name);
const manifest={};for(const name of files){await copyFile(join(source,name),join(target,name));const data=await readFile(join(target,name));manifest[name]={bytes:data.length,sha256:createHash('sha256').update(data).digest('hex')};}
await writeFile(join(target,'manifest.json'),JSON.stringify({version:pkg.version,files:manifest},null,2));
console.log('Runtime local préparé : '+pkg.version+' ('+files.length+' fichiers).');
