"""Check every HTML URL, fragment, dynamic evidence path, and version binding."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup
from collections import Counter
import json,re,hashlib,sys
ROOT=Path(sys.argv[1])if len(sys.argv)>1 else Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/Collision Diagram')
ROOT=ROOT.resolve()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bad=[];outside=[];external=[];counts=Counter();ids={};resources=set();records=[]
def check(value,page,kind):
 if not value or value.startswith('data:'):return
 u=urlsplit(value)
 if u.scheme:external.append(dict(Page=str(page.relative_to(ROOT)),URL=value));return
 target=(page.parent/unquote(u.path)).resolve()if u.path else page
 counts[kind]+=1
 if not target.is_relative_to(ROOT):outside.append(dict(Page=str(page.relative_to(ROOT)),URL=value));return
 if not target.exists():bad.append(dict(Page=str(page.relative_to(ROOT)),URL=value,Reason='missing'));return
 resources.add(str(target.relative_to(ROOT)))
 if u.fragment and target.suffix.lower()in ['.html','.svg']:
  if target not in ids:ids[target]={t['id']for t in BeautifulSoup(target.read_text(encoding='utf-8'),'html.parser').select('[id]')}
  if unquote(u.fragment)not in ids[target]:bad.append(dict(Page=str(page.relative_to(ROOT)),URL=value,Reason='missing fragment'))
for p in sorted(ROOT.rglob('*.html')):
 s=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser');before=len(bad)
 for t in s.find_all(True):
  for attr in ['href','src','xlink:href']:
   if t.get(attr):check(t[attr],p,'StaticHTMLLinks')
 data=s.select_one('#interactiveData')
 if data:
  d=json.loads(data.string or data.get_text());ev={r['event_id']:r for r in d['events']};proof={x['EvidenceID']:x for x in d['evidenceAudit']['SceneEvidence']}
  for r in d['events']:
   for key in ['EvidenceImage','TemplateAsset']:
    if r.get(key):check(r[key],p,'Dynamic'+key)
  for b in s.select('[data-evidence]'):
   for eid in b['data-evidence'].split(','):
    assert eid in proof and proof[eid]['EventID']in ev,(p,eid)
    counts['EvidenceButtonMappings']+=1
  if p.parent.name=='baseline':
   assert '歷史快照（v2）'in s.get_text()
   for suffix in ['diagnosis.json','hotspots.geojson','grouping_audit.json']:assert s.select_one('a[href="v2_'+suffix+'"]'),(p,suffix)
   assert read(p.parent/'v2_diagnosis.json')['Version']=='v2'
   for n in ['interactive.js','interactive.css']:assert (p.parent/n).exists()
  else:
   c=p.parent.name.lower();assert read(p.parent/(c+'_diagnosis.json'))['CaseID']==c
   assert read(p.parent/(c+'_pending_review.json'))['SelectionPolicy']=='image_clue_required_v3.2'
   facts=read(p.parent/(c+'_facts.json'));expected='・'.join(Path(facts['IntersectionDirectory']).name.split('_')[1:]);assert s.h1.get_text()==expected,(p,'wrong intersection')
 records.append(dict(File=p.relative_to(ROOT).as_posix(),LinkFailures=len(bad)-before))
for p in ROOT.rglob('*.css'):
 for value in re.findall(r'url\(\s*[\"\x27]?(.*?)[\"\x27]?\s*\)',p.read_text(encoding='utf-8')):check(value,p,'CSSLinks')
index=BeautifulSoup((ROOT/'index.html').read_text(encoding='utf-8'),'html.parser');cards=index.select('a.intersection-card');assert len(cards)==48
for a in cards:
 c=a.select_one('.case-code').get_text().lower();assert a['href']==c.capitalize()+'/'+c+'_hotspot_map.html'
baseline_rules=BeautifulSoup((ROOT/'inference_rules/baseline_v2_inference_rules.html').read_text(encoding='utf-8'),'html.parser');assert baseline_rules.select_one('a[href="baseline_v2_inference_rules.json"]')and not baseline_rules.select_one('a[href="inference_rules.json"]')
manifest=read(ROOT/'backup_manifest.json')
for r in manifest['SnapshotFiles']:assert sha(ROOT/r['File'])==r['BackupSHA256']
for r in manifest['HistoricalAssets']:assert sha(ROOT/r['File'])==r['SHA256']
assert len(records)==100
report=dict(Pass=not bad and not outside and not external,HTMLPagesChecked=len(records),CurrentCaseReports=48,HistoricalCaseReports=48,OtherHTMLPages=4,CheckedReferences=dict(counts),UniqueLinkedResources=len(resources),BrokenLinks=bad,OutsideBackupLinks=outside,ExternalDependencies=external,CurrentReportsAndIntersectionNamesVerified=True,HistoricalVersionBindingsVerified=True,SourceSnapshotHashesVerified=True,MetadataPathPolicy='原始來源路徑及雜湊為稽核文字，不是網頁執行時依賴的連結。',Pages=records)
(ROOT/'backup_link_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items()if k!='Pages'},ensure_ascii=False,indent=2))
assert report['Pass']
