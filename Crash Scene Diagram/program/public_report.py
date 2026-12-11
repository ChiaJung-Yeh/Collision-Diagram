"""Presentation-only renderer. Diagnostic JSON and geographic records are inputs."""
from pathlib import Path
import json,re,html,shutil
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def e(v):return html.escape(str(v),quote=True)
LEG={'N':'北','NNE':'北北東','NE':'東北','ENE':'東北東','E':'東','ESE':'東南東','SE':'東南','SSE':'南南東','S':'南','SSW':'南南西','SW':'西南','WSW':'西南西','W':'西','WNW':'西北西','NW':'西北','NNW':'北北西'}
def leg(v):return LEG.get(v,v or'路口核心')+'側'if v else'路口核心'
def human(s):
 s=str(s)
 s=re.sub(r'\bE\d{4}\b','事故圖',s)
 for k in sorted(LEG,key=len,reverse=True):
  s=re.sub(r'\b'+k+r'_inbound\b',leg(k)+'進入',s);s=re.sub(r'\b'+k+r'_outbound\b',leg(k)+'離開',s)
  s=re.sub(r'(?<![A-Za-z_0-9])'+k+r'(?![A-Za-z_0-9])',leg(k),s)
 return s
def route(m):
 a=m.get('FromLegID');b=m.get('ToLegID')
 scope=str(m.get('MovementScope',''));lane=str(m.get('Lane',''))
 start=leg(a)+'進入'if a else(human(m['UnmappedOriginDescription'])if m.get('UnmappedOriginDescription')else'路口核心起步'if 'core_area_origin'in scope or'待轉'in lane else'起點待確認')
 end=leg(b)+'離開'if b else'路口內目的位置'if m.get('TargetKind')or m.get('IntendedCoreDestination')or 'core_area_target'in scope else'目的側待確認'
 return start+' → '+end
def name(c):return '・'.join(Path(read(OUT/c.capitalize()/(c+'_facts.json'))['IntersectionDirectory']).name.split('_')[1:])
def proof(ids):return '<button type="button" data-evidence="'+e(','.join(dict.fromkeys(ids)))+'">查看事故圖</button>'if ids else''
def section_logic(x):
 blocks=dict(re.findall(r'【([^】]+)】(.*?)(?=【|$)',x['DiagnosisLogic'],flags=re.S));out=[]
 for title,keys in [('觀察依據',['圖證觀察']),('可能原因',['延伸推論','推論鏈'])]:
  vals=[human(blocks[k])for k in keys if blocks.get(k)]
  if vals:out.append('<p><strong>'+title+'</strong><br>'+e(' '.join(vals))+'</p>')
 if not out:out=['<p>'+e(human(x['DiagnosisLogic']))+'</p>']
 return ''.join(out)
def pending_markup(review,hs):
 cards=[]
 def listing(label,values):
  return '<div class="pending-block"><strong>'+label+'</strong><ul>'+''.join('<li>'+e(human(v))+'</li>'for v in values)+'</ul></div>'if values else''
 for x in review['Items']:
  contexts=[]
  for ctx in x['Contexts']:
   scope='、'.join(dict.fromkeys(str(v)for z in ctx['Grounding']for v in (z.get('LaneScope')or[])))
   scope_text='<p class="meta">限圖面所述通行帶及時期'+('；圖示第 '+e(scope)+' 車道'if scope else'')+'</p>'
   contexts.append('<section class="pending-context" data-context-hot="'+ctx['Hotspot']+'"><div class="pending-tags"><button type="button" data-focus-hot="'+ctx['Hotspot']+'">熱區 '+ctx['Hotspot']+'</button><span>'+e(leg(ctx['LegID']))+'（'+e(ctx['LegID'])+'）</span></div>'+scope_text+listing('具體圖面線索',ctx['Clues'])+listing('推論依據',ctx['InferenceBasis'])+listing('證據不足之處',ctx['StillUncertain'])+listing('人工檢核事項',ctx['ManualChecks'])+'<div class="proof-actions">'+proof(ctx['SceneEvidenceIDs']+ctx['SupportingSceneEvidenceIDs'])+'<button type="button" data-aerial>查看航照</button></div></section>')
  conf='低'if x['Confidence']=='Low'else'中，因果待驗證'
  cards.append('<article class="pending-card" data-pending-id="'+x['PendingID']+'" data-pending-hot="'+','.join(x['RelatedHotspots'])+'" data-pending-confidence="'+x['Confidence']+'"><div class="pending-title"><span class="status-pill">有圖面線索・待人工檢核</span><h3>'+e(x['PossibleProblem'])+'</h3></div><p class="pending-confidence">路肢：'+e('、'.join(leg(l)+'（'+l+'）'for l in x['RelatedLegIDs']))+' · 目前信心：'+conf+'</p>'+''.join(contexts)+'</article>')
 return '<section id="v3checks"><div class="section-title"><span>02</span><h2>可能問題</h2></div><p class="pending-intro">僅列具事故圖或航照線索、但仍需人工查證的問題。</p><div class="check-filters"><label>目前熱區<select id="pendingHotspot"><option value="all">全部</option>'+''.join('<option>'+h['Hotspot']+'</option>'for h in hs)+'</select></label><label>目前信心<select id="pendingConfidence"><option value="all">全部</option><option value="Low">低</option><option value="Medium">中，因果待驗證</option></select></label><label>搜尋可能問題<input id="pendingSearch" type="search" placeholder="搜尋圖面線索或問題"></label><span id="pendingCount" role="status"></span></div><div class="pending-grid">'+''.join(cards)+'</div><p id="pendingEmpty" class="empty" hidden>目前沒有符合篩選條件的圖證問題。</p></section>'

def render_case(d,c,diag,audit,events,review):
 # Reuse the original SVG and controls; never redraw or transform glyphs here.
 s=BeautifulSoup((d/'baseline/v2_hotspot_map.html').read_text(encoding='utf-8'),'html.parser');workspace=s.select_one('.workspace');modal=s.select_one('#imageViewer');hs=diag['Responses'][0]['Hotspots'];title=name(c)
 from pending_review import build_pending
 pending=build_pending(diag,review,read(d/(c+'_facts.json')),audit,events)
 (d/(c+'_pending_review.json')).write_text(json.dumps(pending,ensure_ascii=False,indent=2),encoding='utf-8')
 for p in workspace.select('.note'):p.decompose()
 for h in workspace.select('h2'):
  h.string={'熱區與既有路肢':'熱區與路肢','圖證與方向稽核':'事故圖與行向'}.get(h.get_text(),h.get_text())
 for opt in workspace.select('#legFilter option'):
  if opt.get('value')!='all':opt.string=leg(opt['value'])+'（'+opt['value']+'）'
 for text in list(workspace.find_all(string=True)):
  if text.parent.name in ['script','style']:continue
  changed=str(text).replace('既有路肢','路肢範圍').replace('圖元／狀態點','碰撞示意').replace('附加接觸','其他接觸').replace('圖元顯示／隱藏','碰撞示意顯示／隱藏').replace('整體診斷表 ↓','查看診斷 ↓').replace('點圖元看原圖與方向','點選碰撞示意查看事故圖')
  if changed!=str(text):text.replace_with(changed)
 workspace.select_one('#recordSearch')['placeholder']='搜尋事故編號、碰撞類型或行向'
 workspace.select_one('#selectionDetails').clear();workspace.select_one('#selectionDetails').append('點選地圖上的碰撞示意，查看事故圖與行向。')
 workspace.select_one('#map')['aria-label']='事故熱區、碰撞示意與路肢'
 rows=[]
 for h in hs:
  for l in h['LegDiagnoses']:
   ds=l['Diagnoses'];routes=list(dict.fromkeys(route(m)for m in h['Directions']if(m.get('FromLegID')or m.get('AdjacentLegID')or m.get('AdjacentTargetLegID'))==l['LegID']or(h['MainClassID']=='MC10'and m.get('ToLegID')==l['LegID'])))
   detail=''.join('<details class="diagnosis-detail"><summary>'+e(x['ProblemText'])+'</summary>'+section_logic(x)+'<p><strong>後續查證</strong><br>'+e(human(x['NextEvidence']))+'</p><p class="meta">判斷信心：'+('中'if x['DiagnosisConfidence']=='Medium'else'低')+' · 支持範圍：相應車道／時期的 '+str(x['EvidenceBasis']['IndependentCrashCount'])+' 件事故</p><div class="proof-actions">'+proof(x['EvidenceBasis'].get('FacilitySceneEvidenceIDs',[])+x['EvidenceBasis']['SceneEvidenceIDs'])+'<button type="button" data-aerial>查看航照</button></div></details>'for x in ds)
   rows.append('<tr data-hot="'+h['Hotspot']+'" data-leg="'+l['LegID']+'"><td><button class="locate-hot" data-focus-hot="'+h['Hotspot']+'">'+h['Hotspot']+' ↗</button>'+e(h['MainClass'])+'<br><span class="meta">'+str(h['CaseCount'])+'件事故</span></td><td>'+e(leg(l['LegID']))+'<br><span class="meta">'+l['LegID']+'</span></td><td>'+ '<br>'.join(e(r)for r in routes)+'</td><td>'+ '<br>'.join(e(x['ProblemText'])for x in ds)+'</td><td>'+detail+'</td><td><span class="confidence">'+('中'if l['DiagnosisConfidence']=='Medium'else'低')+'</span></td></tr>')
 body=''.join(rows)or'<tr><td colspan="6">目前未形成重複事故熱區。</td></tr>'
 header='<header class="report-hero"><a class="back-link" href="../index.html">← 路口總覽</a><div class="eyebrow">道路安全觀察 <span>／ '+e(c.upper())+'</span></div><h1>'+e(title)+'</h1><p class="hero-subtitle">事故熱區與道路安全診斷</p><nav class="report-nav"><a href="#map">熱區地圖</a><a href="#diagnosis-section">問題診斷</a><a href="#v3checks">可能問題／人工檢核</a></nav></header>'
 metrics='<div class="report-metrics"><div><b>'+str(len(hs))+'</b><span>事故熱區</span></div><div><b>'+str(sum(len(h['HotspotDiagnoses'])for h in hs))+'</b><span>診斷項目</span></div><div><b>'+str(len({l['LegID']for h in hs for l in h['LegDiagnoses']}))+'</b><span>相關路肢</span></div></div>'
 table='<section id="diagnosis-section"><div class="section-title"><span>01</span><h2>熱區問題診斷</h2></div><div class="table-controls"><span id="rowCount"></span><button id="tableExpand">展開／收合完整表格</button></div><div class="scroll"><table id="diagnosis"><thead><tr><th>熱區與碰撞類型</th><th>相關路肢</th><th>事故行向</th><th>可能問題</th><th>觀察依據與推論</th><th>信心</th></tr></thead><tbody>'+body+'</tbody></table></div></section>'
 processes=pending_markup(pending,hs)
 # Keep necessary interaction fields; omit local source paths and audit metadata.
 public_events=[{k:v for k,v in x.items()if k not in ['SourceImage','SourceSHA256','review_note','ReviewLimit','ExtractionPolicy','FactualSnapshotSources']}for x in events]
 data=dict(events=public_events,hotspots=hs,evidenceAudit=dict(SceneEvidence=[dict(EvidenceID=x['EvidenceID'],EventID=x['EventID'])for x in audit['SceneEvidence']]))
 encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 page='<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+'｜事故熱區與道路安全診斷</title><link rel="stylesheet" href="interactive.css"><link rel="stylesheet" href="public_report.css"></head><body><main>'+header+metrics+str(workspace)+table+processes+'<footer class="report-footer">本報告整理事故熱區及可能原因；原因判斷仍需配合現場查證。</footer>'+str(modal)+'<script id="interactiveData" type="application/json">'+encoded+'</script><script src="interactive.js"></script><script src="v3_interactive.js"></script></main></body></html>'
 (d/(c+'_hotspot_map.html')).write_text(page,encoding='utf-8')
 for n in ['interactive.js','interactive.css','v3_interactive.js','public_report.css']:shutil.copy2(ROOT/n,d/n)
def render_index():
 items=[]
 for r in read(OUT/'baseline_manifest.json')['Cases']:
  c=r['CaseID'];diag=read(OUT/c.capitalize()/(c+'_diagnosis.json'));hs=diag['Responses'][0]['Hotspots'];title=name(c)
  items.append('<a class="intersection-card" href="'+c.capitalize()+'/'+c+'_hotspot_map.html"><span class="case-code">'+c.upper()+'</span><h2>'+e(title)+'</h2><p>'+str(len(hs))+' 個事故熱區 <span>查看分析 →</span></p></a>')
 p='<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>路口安全觀察｜事故熱區與可能原因</title><link rel="stylesheet" href="public_report.css"></head><body><main><header class="report-hero"><div class="eyebrow">道路安全觀察</div><h1>從事故熱區，看見路口問題</h1><p class="hero-subtitle">探索各路口的碰撞分布、可能原因與後續檢查方向</p></header><div class="index-toolbar"><h2>路口分析 <span class="meta">48 處</span></h2><input id="caseSearch" type="search" placeholder="搜尋路口名稱或案例編碼" aria-label="搜尋路口"></div><div id="cases" class="intersection-grid">'+''.join(items)+'</div><p id="noResults" hidden>找不到符合的路口。</p><script>caseSearch.oninput=()=>{let n=0;document.querySelectorAll(".intersection-card").forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(caseSearch.value.toLowerCase());if(!r.hidden)n++});noResults.hidden=n>0}</script></main></body></html>'
 (OUT/'index.html').write_text(p,encoding='utf-8');shutil.copy2(ROOT/'public_report.css',OUT/'public_report.css')
 pending_cases=[read(OUT/r['CaseID'].capitalize()/(r['CaseID']+'_pending_review.json'))for r in read(OUT/'baseline_manifest.json')['Cases']]
 (OUT/'all_pending_reviews.json').write_text(json.dumps(dict(Version='v3',Cases=pending_cases),ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
 for r in read(OUT/'baseline_manifest.json')['Cases']:
  c=r['CaseID'];d=OUT/c.capitalize();render_case(d,c,read(d/(c+'_diagnosis.json')),read(d/(c+'_evidence_audit.json')),[x['properties']for x in read(d/(c+'_all_contact_events.geojson'))['features']],read(d/(c+'_design_review.json')))
 render_index();print('PUBLIC REPORTS 48')
