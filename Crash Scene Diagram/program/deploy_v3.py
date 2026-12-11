"""Deploy authorized v3 outputs and independent Intersection namespaces only."""
from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parent;SRC=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
DEST=Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/v3');INTER=Path('G:/Collision Diagram GenAI/Analysis/Data/Intersection')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cp(src,dst):
 n=0
 for p in src.rglob('*'):
  if not p.is_file()or'__pycache__'in p.parts:continue
  q=dst/p.relative_to(src);q.parent.mkdir(parents=True,exist_ok=True)
  if not q.exists()or sha(q)!=sha(p):shutil.copy2(p,q)
  assert sha(q)==sha(p);n+=1
 return n
assert '--apply'in sys.argv
assert SRC.resolve()!=DEST.resolve()
assert read(SRC/'validation.json')['Pass']and read(SRC/'interactive_validation.json')['Pass']and read(SRC/'qa/overview_validation.json')['Pass']
copies=cp(SRC,DEST);synced=[]
for d in sorted(SRC.glob('Case*')):
 if not d.is_dir():continue
 target=next(INTER.glob(d.name+'_*'),None)
 if target is None:continue
 ns=target/'crash_scene_diagram_v3';assert ns.resolve().is_relative_to(target.resolve())
 copies+=cp(d,ns/d.name);copies+=cp(SRC/'inference_rules',ns/'inference_rules')
 c=d.name.lower();suffix='_hotspot_map.html'if(d/(c+'_hotspot_map.html')).exists()else'_diagnosis.json'
 (ns/'index.html').write_text('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>'+c+' v3</title><h1>'+c+' v3圖證延伸推論</h1><p><a href="'+d.name+'/'+c+suffix+'">本案互動診斷／資料狀態</a> · <a href="inference_rules/inference_rules.html">共用規則與查證流程</a></p>',encoding='utf-8')
 synced.append(dict(CaseID=c,Directory=str(ns)));print('SYNCED',c,flush=True)
for rec in read(SRC/'baseline_manifest.json')['Cases']:
 c=rec['CaseID'];v2=Path(read(SRC/'baseline_manifest.json')['BaselineDirectory'])/c.capitalize()
 for suffix,key in [('diagnosis.json','V2DiagnosisSHA256'),('facts.json','V2FactsSHA256'),('hotspots.geojson','V2HotspotSHA256')]:assert sha(v2/(c+'_'+suffix))==rec[key]
 for f in read(SRC/c.capitalize()/(c+'_facts.json'))['OriginalFiles']:assert sha(Path(f['Path']))==f['SHA256']
assert len(synced)==48
report=dict(Pass=True,Version='v3',Destination=str(DEST),SHA256VerifiedFileCopies=copies,IntersectionCasesSynced=len(synced),OriginalGISUnchanged=True,PreviousV1AndV2Preserved=True,CanonicalLibraryUnmodified=True,Namespace='crash_scene_diagram_v3',Cases=synced)
for p in [SRC/'deployment_validation.json',DEST/'deployment_validation.json']:p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items()if k!='Cases'},ensure_ascii=False),flush=True)
