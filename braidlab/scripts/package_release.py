#!/usr/bin/env python3
"""Build a network-independent single HTML edition and a source distribution."""
from pathlib import Path
import base64, json, re, zipfile
root=Path(__file__).resolve().parents[1]
dist=root/'dist'
html=(dist/'index.html').read_text()
css=(dist/'style.css').read_text()
def module_code(name, exports):
    code=(dist/name).read_text()
    code=re.sub(r'^import .*;\n', '', code, flags=re.M)
    code=re.sub(r'^export ', '', code, flags=re.M)
    return '(()=>{\n'+code+'\nreturn {'+','.join(exports)+'};\n})()'
core_exports=['parseCSV','analyzeSpecimen','summarizeGroups','compareGroups','ENGINE_VERSION','linearRegression']
meta_exports=['fitCalibration','propagateTensileUncertainty','retentionByAngle']
script='const {'+','.join(core_exports)+'}='+module_code('engine.mjs',core_exports)+';\n'
script+='const {createDemo}='+module_code('demo.mjs',['createDemo'])+';\n'
script+='const {inspectInstrumentCSV}='+module_code('importer.mjs',['inspectInstrumentCSV'])+';\n'
script+='const {'+','.join(meta_exports)+'}='+module_code('metrology.mjs',meta_exports)+';\n'
app=re.sub(r'^import .*;\n', '', (dist/'app.mjs').read_text(), flags=re.M)
script=(script+app).replace('</script',r'<\/script')
offline=html.replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>').replace('<script type="module" src="app.mjs"></script>','<script type="module">'+script+'</script>')
offline=offline.replace('<span><a href="BraidLab_Offline.html" download>Download offline app</a></span>','<span>Offline edition · All calculations run on this device</span>')
example=base64.b64encode((dist/'examples/tensile/tensile-35-0-r1.csv').read_bytes()).decode()
offline=offline.replace('href="examples/tensile/tensile-35-0-r1.csv" download',f'href="data:text/csv;base64,{example}" download="synthetic-example.csv"')
(dist/'BraidLab_Offline.html').write_text(offline)
files=[]
for p in sorted(root.rglob('*')):
    if not p.is_file(): continue
    parts=p.relative_to(root).parts
    if any(x in parts for x in ('.git','.openai','node_modules','__pycache__')): continue
    if p.name.endswith(('.zip','.tar','.pyc')): continue
    files.append(p)
archive=dist/'BraidLab_Source.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files:z.write(p,'BraidLab/'+str(p.relative_to(root)))
print(json.dumps({'offline_bytes':(dist/'BraidLab_Offline.html').stat().st_size,'source_zip_bytes':archive.stat().st_size,'source_files':len(files)}))
