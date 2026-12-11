"""Update only public HTML/assets and their renderer, never diagnosis or GIS."""
from pathlib import Path
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parent;SRC=ROOT.parent if ROOT.name=='program'else ROOT/'delivery';DEST=Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/v3');INTER=Path('G:/Collision Diagram GenAI/Analysis/Data/Intersection')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cp(p,q):
 q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);assert sha(p)==sha(q)
assert read(SRC/'html_presentation_validation.json')['Pass'] and read(SRC/'public_interactive_validation.json')['Pass'] and read(SRC/'qa/public_overview_validation.json')['Pass']
assert read(SRC/'pending_interactive_validation.json')['Pass'] and read(SRC/'pending_interactive_validation.json')['CasesChecked']==48
assert SRC.resolve()!=DEST.resolve()
synced=[];count=0
for r in read(SRC/'html_presentation_validation.json')['Files']:
 c=r['CaseID'];d=SRC/c.capitalize();inter=next(INTER.glob(d.name+'_*'));ns=inter/'crash_scene_diagram_v3';assert ns.resolve().is_relative_to(inter.resolve())
 for n in [c+'_hotspot_map.html',c+'_pending_review.json','interactive.js','interactive.css','v3_interactive.js','public_report.css']:
  cp(d/n,DEST/d.name/n);cp(d/n,ns/d.name/n);count+=2
 for p in (d/'qa').glob('public*'):
  if p.is_file():cp(p,DEST/d.name/'qa'/p.name);cp(p,ns/d.name/'qa'/p.name);count+=2
 cp(SRC/'inference_rules/image_grounded_pending_policy.json',ns/'inference_rules/image_grounded_pending_policy.json')
 title=r['IntersectionName'];code=c.upper()
 page='<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'｜路口安全觀察</title><link rel="stylesheet" href="public_report.css"><main><header class="report-hero"><div class="eyebrow">道路安全觀察 ／ '+code+'</div><h1>'+title+'</h1><p class="hero-subtitle">事故熱區與道路安全診斷</p></header><a class="intersection-card" href="'+d.name+'/'+c+'_hotspot_map.html"><h2>查看路口分析 →</h2></a></main></html>'
 (ns/'index.html').write_text(page,encoding='utf-8');cp(SRC/'public_report.css',ns/'public_report.css')
 for p in r['AnalysisFiles']:assert sha(DEST/d.name/p['File'])==p['SHA256'] and sha(ns/d.name/p['File'])==p['SHA256']
 synced.append(c);print('UPDATED',c,flush=True)
for n in ['index.html','all_pending_reviews.json','pending_interactive_validation.json','public_report.css','html_presentation_validation.json','public_interactive_validation.json','README.md']:cp(SRC/n,DEST/n)
cp(SRC/'inference_rules/image_grounded_pending_policy.json',DEST/'inference_rules/image_grounded_pending_policy.json')
for p in (SRC/'qa').glob('public*'):
 if p.is_file():cp(p,DEST/'qa'/p.name)
for p in (SRC/'program').iterdir():
 if p.is_file():cp(p,DEST/'program'/p.name)
report=dict(Pass=True,Presentation='PublicReport_1.2',PublicHTMLCases=len(synced),PossibleProblemItems=read(SRC/'html_presentation_validation.json')['PossibleProblemItems'],ImageClueGateApplied=True,HotspotSelectionLinked=True,IntersectionCasesSynced=len(synced),AnalysisJSONAndGeoJSONUnchanged=True,PerCaseVerifiedFileCopies=count,Namespace='crash_scene_diagram_v3',Cases=synced)
for p in [SRC/'html_presentation_deployment.json',DEST/'html_presentation_deployment.json']:p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items()if k!='Cases'},ensure_ascii=False))
