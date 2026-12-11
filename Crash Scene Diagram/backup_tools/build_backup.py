"""Self-contained v3 snapshot; repair historical URLs only in the backup."""
from pathlib import Path
import json,hashlib,shutil,os
from bs4 import BeautifulSoup
from urllib.parse import urlsplit,unquote
SRC=Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/v3')
DEST=Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/Collision Diagram')
V2=SRC.parent/'v2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
assert SRC.resolve()!=DEST.resolve()and not DEST.resolve().is_relative_to(SRC.resolve())
DEST.mkdir(exist_ok=True);records=[];repairs=[];legacy=[]
source_files=sorted(p for p in SRC.rglob('*')if p.is_file()and'__pycache__'not in p.parts)
for i,p in enumerate(source_files,1):
 q=DEST/p.relative_to(SRC);assert q.resolve().is_relative_to(DEST.resolve());q.parent.mkdir(parents=True,exist_ok=True)
 digest=sha(p)
 if not q.exists()or sha(q)!=digest:shutil.copy2(p,q)
 assert sha(q)==digest
 records.append(dict(File=p.relative_to(SRC).as_posix(),SourceSHA256=digest))
 if i%300==0:print('COPIED_AND_VERIFIED',i,'/',len(source_files),flush=True)

def local_url(value,p,c):
 u=urlsplit(value)
 if u.scheme or value.startswith(('data:','#')):return value
 path=unquote(u.path)
 special={c+'_diagnosis.json':'v2_diagnosis.json',c+'_hotspots.geojson':'v2_hotspots.geojson',c+'_grouping_audit.json':'v2_grouping_audit.json','../inference_rules/inference_rules.html':'../../inference_rules/baseline_v2_inference_rules.html','../index.html':'../../index.html'}
 if path in special:target=special[path]
 elif path in ['interactive.js','interactive.css']:target=path
 elif not (p.parent/path).exists()and(p.parent.parent/path).exists():target='../'+path
 else:target=path
 return target+('?' +u.query if u.query else'')+('#'+u.fragment if u.fragment else'')

def asset_paths(obj):
 if isinstance(obj,dict):
  for k,v in obj.items():
   if k in ['EvidenceImage','TemplateAsset']and isinstance(v,str)and v and not urlsplit(v).scheme and not v.startswith(('../','data:','#')):obj[k]='../'+v
   else:asset_paths(v)
 elif isinstance(obj,list):
  for v in obj:asset_paths(v)

for p in sorted(DEST.glob('Case*/baseline/v2_hotspot_map.html')):
 folder=p.parent.parent.name;c=folder.lower();s=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
 for t in s.find_all(True):
  for attr in ['href','src','xlink:href']:
   value=t.get(attr)
   if not value:continue
   target=local_url(value,p,c)
   if target!=value:repairs.append(dict(File=p.relative_to(DEST).as_posix(),Attribute=attr,Old=value,New=target));t[attr]=target
 data=s.select_one('#interactiveData')
 if data:
  payload=json.loads(data.string or data.get_text());asset_paths(payload);data.string=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 banner=s.new_tag('div');banner['style']='background:#fff1d2;padding:12px;margin:12px 0;color:#684c14';banner.append('歷史快照（v2） · ')
 current=s.new_tag('a',href='../'+c+'_hotspot_map.html');current.string='查看本路口目前報告';banner.append(current);banner.append(' · ');home=s.new_tag('a',href='../../index.html');home.string='返回備份總覽';banner.append(home)
 (s.find('main')or s.find('body')or s).insert(0,banner)
 p.write_text(str(s),encoding='utf-8')
 for name in ['interactive.js','interactive.css']:
  original=V2/folder/name;q=p.parent/name;shutil.copy2(original,q);assert sha(original)==sha(q);legacy.append(dict(File=q.relative_to(DEST).as_posix(),Source=str(original),SHA256=sha(q)))

p=DEST/'inference_rules/baseline_v2_inference_rules.html';s=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
for a in s.select('a[href="inference_rules.json"]'):
 repairs.append(dict(File=p.relative_to(DEST).as_posix(),Attribute='href',Old='inference_rules.json',New='baseline_v2_inference_rules.json'));a['href']='baseline_v2_inference_rules.json'
p.write_text(str(s),encoding='utf-8')

for r in records:
 original=SRC/r['File'];q=DEST/r['File'];assert sha(original)==r['SourceSHA256'],('source changed',original)
 r['BackupSHA256']=sha(q);r['ChangedOnlyForBackupLinks']=r['BackupSHA256']!=r['SourceSHA256']
 assert not r['ChangedOnlyForBackupLinks']or'/baseline/'in r['File']or r['File']=='inference_rules/baseline_v2_inference_rules.html'
info=dict(Pass=True,Source=str(SRC),Destination=str(DEST),SnapshotDate='2026-12-11',EntryPage='index.html',ActiveCaseReports=48,SourceHTMLPages=100,HistoricCaseSnapshots=48,SourceFileCount=len(records),SourceUnchanged=True,CurrentPublicReportsByteIdentical=True,SnapshotFiles=records,HistoricalAssets=legacy,LinkRepairs=repairs)
write(DEST/'backup_manifest.json',info)
(DEST/'BACKUP_INFO.txt').write_text('開啟 index.html 檢視目前48個路口的互動報告。\n本資料夾完整備份v3的報告、圖片、圖元、JSON／GeoJSON、規則及程式。\nCase*/baseline 為v2歷史快照，已標示版本並修正相對連結；歷史規則頁連至其v2資料。\n來源v3及原GIS未修改。功能連結均以本資料夾內檔案為目標。來源路徑及雜湊等稽核文字保留原始記載。\n備份清單：backup_manifest.json；連結與互動檢查：backup_validation.json。\n',encoding='utf-8')
print(json.dumps(dict(Pass=True,SourceFiles=len(records),HTMLPages=100,HistoricAssets=len(legacy),StaticLinkRepairs=len(repairs)),ensure_ascii=False),flush=True)
