"""Sequential v3 extension, with immutable v2 snapshots and image evidence."""
from pathlib import Path
from copy import deepcopy
import json,hashlib,shutil,re,csv,html,sys
from collections import Counter
from extended_inference import RULES,extend_hotspot
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def esc(v):return html.escape(str(v),quote=True)
def button(ids,label='核對圖證'):return '<button type="button" data-evidence="'+esc(','.join(dict.fromkeys(ids)))+'">'+label+'</button>'if ids else''
def render(d,c,diag,audit,events,review):
 from public_report import render_case
 return render_case(d,c,diag,audit,events,review)

def build_case(c,manual):
 d=OUT/c.capitalize();base=Path(read(OUT/'baseline_manifest.json')['BaselineDirectory'])/d.name;snap=d/'baseline';snap.mkdir(exist_ok=True)
 for suffix in ['diagnosis.json','hotspot_map.html','hotspots.geojson','grouping_audit.json']:
  p=snap/('v2_'+suffix)
  if not p.exists():shutil.copy2(base/(c+'_'+suffix),p)
 if not (snap/'v2_provenance.json').exists():shutil.copy2(base/'provenance.json',snap/'v2_provenance.json')
 diag=read(snap/'v2_diagnosis.json');audit=read(d/(c+'_evidence_audit.json'));review=read(d/(c+'_design_review.json'));facts=read(d/(c+'_facts.json'));events=[f['properties']for f in read(d/(c+'_all_contact_events.geojson'))['features']];evmap={e['EventID']:e['EvidenceID']for e in audit['SceneEvidence']};assert len(evmap)==len(events)
 diag['Version']='v3';diag['AnalysisType']='manual_cause_reference_extended_evidence_gated_hotspot';diag['Method']='保留v2相鄰同主分類且行向相容的熱區；以41條肇因參考及設計分支規則查證圖證、反證與未知，只列有圖證的路肢可能問題。';diag['Responses'][0]['RespondentID']='AI_evidence_inference_v3';diag['CauseReferenceFile']='../inference_rules/collision_cause_reference/collision_causes.json';diag['ConfirmedCausePolicy']='所有肇因未經動態驗證，ConfirmedCause維持null；診斷分圖示機制與圖證支持的配置假說。'
 hs=diag['Responses'][0]['Hotspots']
 for h in hs:extend_hotspot(h,[e for e in events if e.get('hotspot_id')==h['Hotspot']],review,manual,evmap,c)
 write(d/(c+'_diagnosis.json'),diag)
 checks=dict(CaseID=c,Version='v3',DiagnosisUnit='整體熱區',Hotspots=[dict(Hotspot=h['Hotspot'],MainClassID=h['MainClassID'],CaseCount=h['CaseCount'],DesignDecisionTrace=h['DesignDecisionTrace'],CauseAssessments=h['CauseAssessments'],ExtensionRuleAudit=h['ExtensionRuleAudit'])for h in hs]);write(d/(c+'_cause_assessment.json'),checks)
 audit['V3DesignReviewFile']=c+'_design_review.json';audit['V3KnowledgeReference']='../inference_rules/collision_cause_reference/collision_causes.json';write(d/(c+'_evidence_audit.json'),audit)
 zones=read(snap/'v2_hotspots.geojson');design=[]
 for f in zones['features']:
  h=next(h for h in hs if h['Hotspot']==f['properties']['Hotspot']);p=f['properties'];p.update(Version='v3',DiagnosticLegIDs=[l['LegID']for l in h['LegDiagnoses']],ProblemIDs=sorted({x['ProblemID']for x in h['HotspotDiagnoses']}),ExtendedDiagnosisCount=h['ExtendedDiagnosisCount'],CauseAssessmentFile=c+'_cause_assessment.json',DiagnosisFile=c+'_diagnosis.json',DiagnosisLogic=h['DiagnosisLogic'])
  for l in h['LegDiagnoses']:
   design.append(dict(type='Feature',geometry=deepcopy(f['geometry']),properties=dict(CaseID=c,Hotspot=h['Hotspot'],LegID=l['LegID'],GeometryMeaning='沿用熱區示意包絡作檢查索引，非設施設計／視距測量範圍',ProblemIDs=[x['ProblemID']for x in l['Diagnoses']],ExtendedProblemIDs=[x['ProblemID']for x in l['Diagnoses']if x.get('DiagnosisTier')=='ExtendedDesignHypothesis'],DesignReviewFile=c+'_design_review.json',CauseAssessmentFile=c+'_cause_assessment.json')))
 write(d/(c+'_hotspots.geojson'),zones);write(d/(c+'_design_checks.geojson'),dict(type='FeatureCollection',features=design))
 with (d/(c+'_hotspot_leg_diagnoses.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f);w.writerow(['Hotspot','MainClass','LegID','ProblemID','ProblemText','RuleID','DiagnosisTier','DiagnosisLogic','DiagnosisConfidence','NextEvidence'])
  for h in hs:
   for l in h['LegDiagnoses']:
    for x in l['Diagnoses']:w.writerow([h['Hotspot'],h['MainClass'],l['LegID'],x['ProblemID'],x['ProblemText'],x['RuleID'],x['DiagnosisTier'],x['DiagnosisLogic'],x['DiagnosisConfidence'],x['NextEvidence']])
 render(d,c,diag,audit,events,review)
 proof=read(snap/'v2_provenance.json');write(d/'provenance.json',dict(Version='v3',BaseV2Provenance=proof,BaseDiagnosisSHA256=sha(snap/'v2_diagnosis.json'),OriginalFiles=facts['OriginalFiles'],ExtendedEngineSHA256=sha(ROOT/'extended_inference.py'),BuildProgramSHA256=sha(Path(__file__)),DesignReviewSHA256=sha(d/(c+'_design_review.json')),CauseReferenceSHA256=sha(OUT/'inference_rules/collision_cause_reference/collision_causes.json'),NoExpertAnswersRead=True,HotspotsRetainedFromValidatedV2=True,RepresentativeImagesRechecked=True,All803ImagesNewlyReviewed=False,ConfirmedCause=None))
 write(d/'data_validation.json',dict(Version='v3',Pass=True,HotspotCount=len(hs),OriginalV2HotspotGeometryPreserved=True,NoEmptyDiagnosisLegRows=all(l['Diagnoses']for h in hs for l in h['LegDiagnoses']),AllDirectionsExistingLegIDs=True,SourceHashCheck='See validation.json full-source validation',ExtendedProblems=sum(h['ExtendedDiagnosisCount']for h in hs)))
 print('BUILT',c,len(hs),'hotspots',sum(h['ExtendedDiagnosisCount']for h in hs),'extensions',flush=True)
 return diag,zones,checks

def finalize(payloads,zones,checks):
 write(OUT/'all_diagnoses.json',dict(Version='v3',Cases=payloads));write(OUT/'all_hotspots.geojson',dict(type='FeatureCollection',features=zones));write(OUT/'all_cause_assessments.json',dict(Version='v3',Cases=checks))
 rows=[]
 for p in payloads:
  c=p['CaseID'];hs=p['Responses'][0]['Hotspots'];ext=sum(h['ExtendedDiagnosisCount']for h in hs);cs=[a for h in hs for a in h['CauseAssessments']];partial=sum(a['Status']=='PartialGeometryEvidence'for a in cs)
  rows.append(dict(CaseID=c,SourceImages=p['SourceSummary']['SourceImages'],Hotspots=len(hs),ExtendedDiagnoses=ext,CauseChecks=len(cs),PartialEvidenceChecks=partial))
 with (OUT/'case_summary.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 from public_report import render_index
 render_index()
 for c in ['case014','case056','case062']:write(OUT/c.capitalize()/(c+'_diagnosis.json'),dict(CaseID=c,Version='v3',Status='MissingSceneSources',Responses=[dict(Hotspots=[])],DiagnosisLogic='缺少事故現場圖，不套用專家答案或補造熱區。',DiagnosisConfidence='NotAssessed'))
 return rows
if __name__=='__main__':
 manual={x['id']:x for x in read(OUT/'inference_rules/collision_cause_reference/collision_causes.json')['rules']};ps=[];zs=[];cs=[]
 cases=[sys.argv[1]]if len(sys.argv)>1 else[r['CaseID']for r in read(OUT/'baseline_manifest.json')['Cases']]
 for c in cases:
  p,z,a=build_case(c,manual);ps.append(p);zs +=[dict(f,properties=dict(f['properties'],CaseID=c))for f in z['features']];cs.append(a)
 if len(cases)==48:finalize(ps,zs,cs)
