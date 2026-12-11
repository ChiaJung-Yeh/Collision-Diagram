"""Presentation checks and proof that analysis/GIS data were not changed."""
from pathlib import Path
import json,hashlib
from bs4 import BeautifulSoup
from public_report import name,human
from extended_inference import turning
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
BASE=Path('G:/Collision Diagram GenAI/Analysis/7_Crash Scene Diagram/v3')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records=[];analysis_files=0;hotspot_count=0;pending_count=0;source_counts={};low_count=0
for r in read(OUT/'baseline_manifest.json')['Cases']:
 c=r['CaseID'];d=OUT/c.capitalize();h=d/(c+'_hotspot_map.html');s=BeautifulSoup(h.read_text(encoding='utf-8'),'html.parser');diag=read(d/(c+'_diagnosis.json'));hs=diag['Responses'][0]['Hotspots'];data=read(d/(c+'_cause_assessment.json'))
 assert s.h1.get_text()==name(c) and c.upper()in s.select_one('.eyebrow').get_text()
 assert not s.select('.note')and not s.find(string='左轉設計檢查流程')
 pending=read(d/(c+'_pending_review.json'))
 assert s.select_one('#v3checks h2').get_text()=='可能問題'
 cards=s.select('[data-pending-id]');assert len(cards)==len(pending['Items'])
 assert not s.select('#v3checks details')
 audit=read(d/(c+'_evidence_audit.json'));facts=read(d/(c+'_facts.json'));review=read(d/(c+'_design_review.json'));events={f['properties']['event_id']:f['properties']for f in read(d/(c+'_all_contact_events.geojson'))['features']};proof={x['EvidenceID']:x for x in audit['SceneEvidence']};observations={x['ObservationID']:x for x in review['Observations']};sites={x['FactID']:x for x in facts['SiteFacts']}
 original={h['Hotspot']+':DIAGNOSIS:'+str(i):x for h in hs for i,x in enumerate(h['HotspotDiagnoses'])}
 expected={k for k,x in original.items()if x['DiagnosisTier']=='ExtendedDesignHypothesis'or x['EvidenceBasis'].get('SiteFactID')}
 for h0 in hs:
  if h0['MainClassID']not in ['MC06','MC08']:continue
  for n0,x0 in enumerate(h0['HotspotDiagnoses']):
   for o0 in observations.values():
    if o0['Facts'].get('inner_straight_only_with_turn')is not True or o0['LegID']not in x0['TargetLegIDs']:continue
    if any(eid in x0['EvidenceBasis']['SceneEvidenceIDs']and any(m.get('FromLegID')==o0['LegID']for m in turning(events[proof[eid]['EventID']],'left'))for eid in o0['SceneEvidenceIDs']):expected.add(h0['Hotspot']+':DIAGNOSIS:'+str(n0))
 actual=[]
 assert len({i['ProblemKey']for i in pending['Items']})==len(pending['Items'])
 for card,item in zip(cards,pending['Items']):
  assert card.h3.get_text()==item['PossibleProblem'] and item['ConfirmedProblem']is False
  assert len(item['RelatedLegIDs'])==1 and set(item['RelatedLegIDs'])<=set(diag['DirectionConvention']['ExistingLegIDs'])
  assert item['AvailableEvidence']and item['SceneEvidenceIDs']and item['Contexts']
  assert len(item['Contexts'])==len({(ctx['Hotspot'],ctx['LegID'])for ctx in item['Contexts']})
  assert set(item['RelatedHotspots'])=={ctx['Hotspot']for ctx in item['Contexts']}
  assert len(card.select('[data-context-hot]'))==len(item['Contexts'])
  for ctx in item['Contexts']:
   assert ctx['Clues']and ctx['InferenceBasis']and ctx['ManualChecks']and ctx['Grounding']
   assert ctx['LegID']in item['RelatedLegIDs']
   for g in ctx['Grounding']:
    x=original[g['SourceKey']];assert ctx['LegID']in x['TargetLegIDs']and g['PositiveFacts']
    assert set(g['SupportingSceneEvidenceIDs'])<=set(x['EvidenceBasis']['SceneEvidenceIDs'])
    if g['DerivedRuleID']!='G01':assert g['SupportingSceneEvidenceIDs']==x['EvidenceBasis']['SceneEvidenceIDs']
    assert all(events[proof[e]['EventID']].get('hotspot_id')==ctx['Hotspot']for e in g['SupportingSceneEvidenceIDs'])
    if g['Kind']=='DesignReview':
     o=observations[g['ObservationID']];assert o['LegID']==ctx['LegID']and g['Observation']==o['Observation'];assert all(o['Facts'].get(f)is True for f in g['PositiveFacts']);assert set(g['FacilitySceneEvidenceIDs'])<=set(o['SceneEvidenceIDs'])
    else:
     f=sites[g['SiteFactID']];assert f['LegID']==ctx['LegID']and g['Observation']==f['ObservedStatement'];assert set(g['PositiveFacts'])<=set(f['Tags'])
    for eid in g['FacilitySceneEvidenceIDs']:
     assert eid in proof and sha(Path(proof[eid]['SourceImage']))==proof[eid]['SourceSHA256']
  assert not card.has_attr('hidden')and'hide'not in card.get('class',[])
  for source in item['Sources']:
   assert source['SourceKind']=='ImageGroundedDiagnosis';actual.append(source['SourceKey']);source_counts[source['SourceKind']]=source_counts.get(source['SourceKind'],0)+1
 assert len(actual)==len(set(actual))and set(actual)==expected==set(pending['SourceCoverageKeys'])
 assert {r['SourceKey']for r in pending['SelectionAudit']if r['Decision']=='Retained'}==expected
 assert all(r['Decision']=='Excluded'for r in pending['SelectionAudit']if r['SourceKind']!='Diagnosis')
 pending_count+=len(cards)
 assert len(s.select('#diagnosis tbody tr[data-hot]'))==sum(len(x['LegDiagnoses'])for x in hs)
 assert len(s.select('.diagnosis-detail'))==sum(len(l['Diagnoses'])for x in hs for l in x['LegDiagnoses'])
 text=s.get_text(' ',strip=True)
 for phrase in ['SHA256','DiagnosisLogic','PDF零度','圖證稽核附錄','v3延伸','左轉設計檢查流程']:assert phrase not in text,(c,phrase)
 for x in s.select('a[href],script[src],link[href],img[src]'):
  p=x.get('href')or x.get('src')
  if not p or p.startswith(('#','http:','https:','data:')):continue
  assert (d/p).exists(),(c,p)
 files=[]
 for p in list(d.glob('*.json'))+list(d.glob('*.geojson')):
  if p.name.endswith('_pending_review.json'):continue
  original=BASE/d.name/p.name
  assert sha(p)==sha(original),(c,'analysis changed',p.name)
  files.append(dict(File=p.name,SHA256=sha(p)));analysis_files+=1
 records.append(dict(CaseID=c,IntersectionName=name(c),HTMLSHA256=sha(h),HotspotCount=len(hs),PendingCount=len(cards),AnalysisFiles=files));hotspot_count+=len(hs)
for n in ['all_diagnoses.json','all_cause_assessments.json','all_hotspots.geojson','baseline_manifest.json']:
 assert sha(OUT/n)==sha(BASE/n);analysis_files+=1
assert len(records)==48 and hotspot_count==97
assert source_counts=={'ImageGroundedDiagnosis':55} and pending_count==48
assert read(OUT/'all_pending_reviews.json')['Cases']==[read(OUT/r['CaseID'].capitalize()/(r['CaseID']+'_pending_review.json'))for r in records]
index=BeautifulSoup((OUT/'index.html').read_text(encoding='utf-8'),'html.parser');assert len(index.select('.intersection-card'))==48
v=dict(Pass=True,Presentation='PublicReport_1.2',Cases=48,Hotspots=97,PossibleProblemItems=pending_count,UnverifiedSourceRecords=sum(source_counts.values()),SourceCoverage=source_counts,AllImageGrounded=True,ReferenceOnlyCandidatesExcluded=True,NoGenericCollisionOnlyItems=True,UnchangedAnalysisAndGISFiles=analysis_files,AnalysisUnchanged=True,AllCasesFilteredAgainstImageClues=True,DeveloperNotesRemoved=True,NamedIntersectionTitles=True,CaseCodeRetainedAsSmallText=True,Files=records)
(OUT/'html_presentation_validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in v.items()if k!='Files'},ensure_ascii=False))
