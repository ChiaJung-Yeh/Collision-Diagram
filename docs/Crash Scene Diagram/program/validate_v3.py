"""Validate actual source hashes, evidence scope, retained GIS, and aggregate outputs."""
from pathlib import Path
import json,hashlib,re
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote
from extended_inference import RULES,subset,unique
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,a):
  for k,v in a:
   if k in ['href','src']and v and not v.startswith(('#','data:','http:','https:')):self.links.append(v)
manifest=read(OUT/'baseline_manifest.json');base=Path(manifest['BaselineDirectory']);sources={};originals={};results=[];reviewed=set();counts=Counter();tiers=Counter();rules=Counter();confidence=Counter();supportchecks=Counter()
for rec in manifest['Cases']:
 c=rec['CaseID'];d=OUT/c.capitalize();v2=base/d.name;facts=read(d/(c+'_facts.json'));audit=read(d/(c+'_evidence_audit.json'));rv=read(d/(c+'_design_review.json'));diag=read(d/(c+'_diagnosis.json'));hot=read(d/(c+'_hotspots.geojson'));events=[f['properties']for f in read(d/(c+'_all_contact_events.geojson'))['features']];hs=diag['Responses'][0]['Hotspots'];old=read(v2/(c+'_diagnosis.json'))['Responses'][0]['Hotspots'];legs=set(diag['DirectionConvention']['ExistingLegIDs']);evmap={e['EventID']:e['EvidenceID']for e in audit['SceneEvidence']};proofmap={e['EvidenceID']:e for e in audit['SceneEvidence']};obsmap={o['ObservationID']:o for o in rv['Observations']}
 assert diag['Version']=='v3' and len(hs)==len(old)
 for suffix,k in [('diagnosis.json','V2DiagnosisSHA256'),('facts.json','V2FactsSHA256'),('hotspots.geojson','V2HotspotSHA256')]:assert sha(v2/(c+'_'+suffix))==rec[k],(c,'v2 modified')
 assert sha(d/(c+'_design_review.json'))==rec['V3ReviewSHA256']
 for f in facts['OriginalFiles']:
  assert sha(f['Path'])==f['SHA256'],(c,f['Path']);originals[f['Path']]=f['SHA256']
 original_legs=read(Path(facts['IntersectionDirectory'])/'road_legs.geojson')['features'];assert {f['properties']['LegID']if 'LegID'in f['properties']else f['properties'].get('leg_id')for f in original_legs}==legs,(c,'leg schema')
 for e in audit['SceneEvidence']:
  p=e['SourceImage'];assert sha(p)==e['SourceSHA256'];sources[p]=e['SourceSHA256'];assert (d/e['EvidenceImage']).exists()
 assert len({e['SourceImage']for e in audit['SceneEvidence']})==facts['SourceCount']
 assert sha(audit['Aerial']['Path'])==audit['Aerial']['SHA256']
 for o in rv['Observations']:
  assert o['LegID'] is None or o['LegID']in legs
  for p in o['EvidenceFiles']:assert p['EvidenceID']in proofmap and sha(p['SourceImage'])==p['SHA256']
  assert set(o['SceneEvidenceIDs'])=={p['EvidenceID']for p in o['EvidenceFiles']}
  reviewed.update((c,e)for e in o['SceneEvidenceIDs'])
 # Every collision glyph and its recorded rotation stays exactly as v2.
 for suffix in ['all_contact_events.geojson','crash_symbols.geojson']:
  assert read(d/(c+'_'+suffix))==read(v2/(c+'_'+suffix)),(c,'glyph mutation')
 assert [f['geometry']for f in hot['features']]==[f['geometry']for f in read(v2/(c+'_hotspots.geojson'))['features']]
 case_ext=0
 for h,b in zip(hs,old):
  assert h['Hotspot']==b['Hotspot'] and h['CaseCount']==b['CaseCount'] and h['MainClassID']==b['MainClassID']
  es=[e for e in events if e.get('hotspot_id')==h['Hotspot']];assert unique(es)==h['CaseCount'],(c,h['Hotspot'],'case count')
  assert len(h['LegDiagnoses'])==len(b['LegDiagnoses'])
  counts['Hotspots']+=1;counts['LegRows']+=len(h['LegDiagnoses']);counts['CauseChecks']+=len(h['CauseAssessments'])
  for l in h['LegDiagnoses']:assert l['LegID']in legs and l['Diagnoses']
  for m in h['Directions']:
   for key in ['FromLegID','ToLegID','AdjacentLegID','AdjacentTargetLegID']:assert m.get(key)is None or m[key]in legs
  for a in h['CauseAssessments']:
   assert a['ConfirmedCause'] is None and a['Status']in ['PartialGeometryEvidence','NeedsEvidence'];supportchecks[a['Status']]+=1
   if a['ReferenceRuleID']=='C40'and a['Status']=='PartialGeometryEvidence':assert any(o['Facts'].get('t_junction')for o in rv['Observations'])
  for x in h['HotspotDiagnoses']:
   assert x['ConfirmedCause'] is None and x['DiagnosisLogic'] and x['DiagnosisConfidence']in ['Low','Medium']
   assert set(x['TargetLegIDs'])<=legs and x['TargetLegIDs'];assert x['EvidenceBasis']['SceneEvidenceIDs']
   assert set(x['EvidenceBasis']['SceneEvidenceIDs'])<=set(proofmap)
   tiers[x['DiagnosisTier']]+=1;confidence[x['DiagnosisConfidence']]+=1
   # Main explanation is aggregate; specific IDs remain only in evidence indices.
   assert not any(e['case_id']in x['DiagnosisLogic']for e in es),(c,'individual explanation')
   if x['DiagnosisTier']=='ExtendedDesignHypothesis':
    counts['ExtendedDiagnoses']+=1;case_ext+=1;rules[x['RuleID']]+=1;r=next(r for r in RULES if r['RuleID']==x['RuleID']);o=obsmap[x['EvidenceBasis']['ReviewObservationID']]
    assert all(o['Facts'].get(k)is True for k in r['Require']) and not any(o['Facts'].get(k)is True for k in r['Block'])
    subset_events=subset(es,o,r,evmap);assert sorted({evmap[e['event_id']]for e in subset_events})==x['EvidenceBasis']['SceneEvidenceIDs']
    assert unique(subset_events)==x['EvidenceBasis']['IndependentCrashCount']
    assert x['EvidenceBasis']['FacilitySceneEvidenceIDs']==o['SceneEvidenceIDs']
    assert o['LegID']in x['TargetLegIDs']
  assert h['ExtendedDiagnosisCount']==sum(x['DiagnosisTier']=='ExtendedDesignHypothesis'for x in h['HotspotDiagnoses'])
  for l in h['LegDiagnoses']:assert l['Diagnoses']==[x for x in h['HotspotDiagnoses']if l['LegID']in x['TargetLegIDs']]
 counts['SourceImages']+=facts['SourceCount'];counts['ContactRecords']+=len(events)
 summary=dict(CaseID=c,Pass=True,Version='v3',Hotspots=len(hs),ExtendedDiagnoses=case_ext,SourceImages=facts['SourceCount'],SourceHashesVerified=True,OriginalGISUnchanged=True,OriginalV2Unchanged=True,CanonicalGlyphsAndRotationsUnchanged=True,HotspotGeometryAndMembershipUnchanged=True,ExistingLegIDsOnly=True,NoEmptyDiagnosisLegRows=True,EvidenceGatesVerified=True)
 write(d/'data_validation.json',summary);results.append(summary)
assert len(results)==48 and len(sources)==803 and counts['Hotspots']==97
all_d=read(OUT/'all_diagnoses.json');assert all_d['Cases']==[read(OUT/r['CaseID'].capitalize()/(r['CaseID']+'_diagnosis.json'))for r in results]
assert len(read(OUT/'all_hotspots.geojson')['features'])==97
assert len(read(OUT/'inference_rules/inference_rules.json')['ManualReferenceRules'])==41
for f in read(OUT/'inference_rules/reference_manifest.json')['Files']:
 assert sha(OUT/'inference_rules/collision_cause_reference'/f['Name'])==f['SHA256']
broken=[]
for p in [OUT/'index.html',OUT/'inference_rules/inference_rules.html']+[OUT/r['CaseID'].capitalize()/(r['CaseID']+'_hotspot_map.html')for r in results]:
 parser=Links();parser.feed(p.read_text(encoding='utf-8'))
 for link in parser.links:
  q=(p.parent/unquote(link.split('#')[0].split('?')[0])).resolve()
  if q.name=='validation.json':continue
  if not q.exists():broken.append([str(p),link])
assert not broken,broken
for c in ['case014','case056','case062']:assert read(OUT/c.capitalize()/(c+'_diagnosis.json'))['Status']=='MissingSceneSources'
out=dict(Pass=True,Version='v3',SceneCases=48,MissingSceneCases=['case014','case056','case062'],Counts=dict(counts),DiagnosisTiers=dict(tiers),ExtensionRulesFired=dict(rules),DiagnosisConfidence=dict(confidence),CauseChecks=dict(supportchecks),VerifiedUniqueSourceImages=len(sources),VerifiedOriginalGISFiles=len(originals),RepresentativeFacilityEvidenceIndices=len(reviewed),OriginalV2Unchanged=True,CanonicalGlyphsAndRotationsUnchanged=True,HotspotGeometryAndMembershipUnchanged=True,NoBrokenReportLinks=True,ConfirmedCauses=0,Limitations=['僅代表圖補核；完整803圖的既有事實沿用v2，並核對來源SHA256','靜態圖與航照不保證同日期，視線、需求、速度及號誌需動態驗證','沒有將無專用道與未偏心重複列缺失；未偏心需幾何及遮擋證據','缺資料案例不推論'],Cases=results)
write(OUT/'validation.json',out);print(json.dumps({k:v for k,v in out.items()if k!='Cases'},ensure_ascii=False,indent=2))
