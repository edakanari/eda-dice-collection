/** Khronos validator; dependency is supplied as a path, never bundled at runtime. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const validator=await import(pathToFileURL(path.resolve(process.argv[2]??'../validation-tools/node_modules/gltf-validator/index.js')).href);
const files=[];
async function walk(dir){for(const entry of await fs.readdir(dir,{withFileTypes:true})){const p=path.join(dir,entry.name);if(entry.isDirectory())await walk(p);else if(p.endsWith('.glb'))files.push(p);}}
await walk(path.join(root,'models'));files.sort();
const results=[];
for(const file of files){
 const bytes=await fs.readFile(file);const report=await validator.validateBytes(new Uint8Array(bytes),{uri:path.relative(root,file),maxIssues:1000});
 results.push({model:path.relative(root,file),errors:report.issues.numErrors,warnings:report.issues.numWarnings,infos:report.issues.numInfos,messages:report.issues.messages});
 if(report.issues.numErrors||report.issues.numWarnings)console.log('ISSUES',path.relative(root,file),report.issues.numErrors,report.issues.numWarnings);
 if(results.length%50===0)console.log('VALIDATED',results.length);
}
await fs.writeFile(path.join(root,'docs/gltf-validation.json'),JSON.stringify(results,null,2)+'\n');
const sum=k=>results.reduce((a,r)=>a+r[k],0);
console.log(JSON.stringify({models:results.length,errors:sum('errors'),warnings:sum('warnings'),infos:sum('infos')}));
process.exitCode=sum('errors')||sum('warnings')?1:0;
