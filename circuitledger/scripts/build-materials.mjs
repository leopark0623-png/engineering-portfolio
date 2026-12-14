/** Optional documentation/source bundle build. App runtime and tests do not need marked. */
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
let marked;
try { ({marked}=await import('marked')); }
catch {
  const runtimeModules=process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES;
  if(!runtimeModules)throw new Error('Run npm install to install the optional marked documentation dependency.');
  const require=createRequire(import.meta.url);
  const entry=require.resolve('marked',{paths:[runtimeModules]});
  ({marked}=await import(pathToFileURL(entry).href));
}
const documents=[
 ['README.md','index.html','Project overview','en'],
 ['docs/MODEL_NOTES.md','model.html','Model & equations','en'],
 ['docs/VALIDATION.md','validation.html','Verification record','en'],
];
const style=`*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#19243a;font:17px/1.75 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}header{background:#111d32;color:#fff;padding:20px 5%;display:flex;gap:24px;align-items:center;flex-wrap:wrap}header strong{font-size:21px}header a{color:#cddcfc;text-decoration:none;font-size:15px}header a:hover{text-decoration:underline}.wrap{max-width:1000px;margin:36px auto;padding:0 24px}main{background:white;border:1px solid #dde4ee;border-radius:16px;padding:40px 48px;box-shadow:0 10px 30px #10233d08}h1{font-size:34px;line-height:1.2;letter-spacing:-.03em;margin-top:0}h2{font-size:24px;line-height:1.35;margin-top:38px;border-bottom:1px solid #e6ebf2;padding-bottom:10px}h3{font-size:19px;margin-top:26px}p{margin:14px 0}a{color:#215bd7;overflow-wrap:anywhere}table{display:block;overflow:auto;width:100%;border-collapse:collapse;font-size:15px;margin:22px 0}th,td{padding:12px 14px;border:1px solid #dce3ed;text-align:left;min-width:130px}th{background:#f3f6fb}pre{background:#101d33;color:#e2edff;padding:20px;border-radius:10px;overflow:auto;line-height:1.65;font-size:14px}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}p code,li code{background:#eff4fc;padding:2px 5px;border-radius:4px;font-size:.9em;overflow-wrap:anywhere}blockquote{border-left:4px solid #2e64eb;padding:1px 18px;margin:24px 0;background:#f6f9fe}li{margin:7px 0}footer{padding:22px 0;color:#57677c;font-size:14px}@media(max-width:600px){body{font-size:16px}.wrap{margin:20px auto;padding:0 12px}main{padding:24px 20px}h1{font-size:28px}header{gap:14px}}@media print{header,footer{display:none}body{background:white}main{padding:0;border:0;box-shadow:none}.wrap{max-width:none;margin:0;padding:0}h2,h3{break-after:avoid}pre{white-space:pre-wrap;color:black;background:#eee}table{font-size:12px}}`;
const out=resolve(root,'dist/docs');mkdirSync(out,{recursive:true});
for(const [source,target,title,lang]of documents){
 let text=readFileSync(resolve(root,source),'utf8');
 const rewrites={'docs/MODEL_NOTES.md':'model.html','docs/PRODUCT_STRATEGY.md':'strategy.html','docs/OWNER_GUIDE_KO.md':'guide.html','docs/VALIDATION.md':'validation.html'};
 for(const [from,to]of Object.entries(rewrites))text=text.replaceAll(`](${from})`,`](${to})`);
 const content=marked.parse(text,{gfm:true});
 const nav=documents.map(([,url,label])=>`<a href="./${url}">${label}</a>`).join('');
 writeFileSync(resolve(out,target),`<!doctype html><html lang="${lang}"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} · CircuitLedger</title><style>${style}</style></head><body><header><strong>CircuitLedger</strong><a href="../index.html">Open workspace</a>${nav}</header><div class="wrap"><main>${content}</main><footer>Engineering software project · December 2026 · Assumptions and verification are documented explicitly.</footer></div></body></html>`);
}
const downloads=resolve(root,'dist/downloads');mkdirSync(downloads,{recursive:true});
execFileSync('python3',['-c',String.raw`
import sys,zipfile,pathlib
root=pathlib.Path(sys.argv[1]);target=root/'dist/downloads/CircuitLedger_Source.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(root.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(root)
  if any(x in {'.git','.openai','node_modules','.build','qa','tmp','downloads'} for x in rel.parts):continue
  if p.name in {'PROJECT_BRIEF.md','responsive-check.html','.DS_Store'} or p.suffix in {'.log','.gz','.zip'}:continue
  z.write(p,pathlib.PurePosixPath('CircuitLedger')/rel)
print('Source archive:',target.stat().st_size,'bytes')
`,root],{stdio:'inherit'});
console.log('Built three documentation pages and the complete source bundle.');
