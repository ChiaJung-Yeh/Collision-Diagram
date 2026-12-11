"""Only positive image clues justify a possible problem; manuals alone never do."""
import re
from extended_inference import RULES,subset,turning
FAMILIES={
 'left_shared':('直左共用配置可能干擾轉向準備與續行','核對所述共用車道的合法行向、左轉等待與選道位置，觀察是否與續行車互相干擾。'),
 'near_crossing':('轉向或入格導入與續行通路可能交織','核對所述起始通行帶、分隔端點、目的位置與允許行向，錄製導入路徑及續行車的相遇時序。'),
 'core_wait':('待轉起步位置可能暴露於穿越車流','測繪待轉格前緣與穿越通路，疊合實際掃掠及逐秒放行，確認暴露範圍。'),
 'curb_operation':('路側停靠操作可能干擾外側續行','核對圖示停靠位置及意圖，記錄實際占用、減速與繞行，確認是否影響相應續行通路。'),
 'pedestrian_exit':('轉向出口與行人穿越的空間交會可能增加衝突','核對圖示行穿線與轉向出口的相對位置，再記錄轉彎速度、可見性及人車放行重疊。'),
 'wide_band':('較寬共用通行帶可能增加並行與選道不確定','複測圖示寬度，記錄車種並行、通行位置及轉向掃掠，確認寬度配置是否實際影響路徑。'),
 'offset_sight':('左轉等待位置與對向視線可能不相容','複測已見偏移及遮擋條件，確認實際眼高視線、車種與對向車首次可見時間。'),
 'turn_marking':('圖示直行車道與實際轉向路徑可能不相容','核對圖示箭頭的適用車種、時段與合法行向，觀察上游選道及實際轉向起點，確認是否涉及配置或管制適用問題。')}
RULE_FAMILY={'X01':'left_shared','X03':'left_shared','X02':'offset_sight','X04':'near_crossing','X05':'near_crossing','X06':'near_crossing','X07':'near_crossing','X08':'curb_operation','X09':'core_wait','X10':'pedestrian_exit','R_Problem_02':'left_shared','R_Problem_11':'wide_band','R_Problem_15':'near_crossing'}
SITE_TAGS={'R_Problem_02':{'marked_shared_left'},'R_Problem_11':{'width_comparison_parallel'},'R_Problem_15':{'mixed_carriageway_bands','cross_slow_band'}}
def distinct(values):return list(dict.fromkeys(x for x in values if x))
def mechanism(x):
 parts=dict(re.findall(r'【([^】]+)】(.*?)(?=【|$)',x['DiagnosisLogic'],flags=re.S))
 return parts.get('延伸推論')or parts.get('推論鏈')or'圖示配置與相應通路的位置關係可能影響通行，因果關聯仍待查證。'
def build_pending(diag,review,facts,audit,events):
 items={};selection=[];eligible=[];obs={x['ObservationID']:x for x in review['Observations']};sites={x['FactID']:x for x in facts['SiteFacts']};proof={x['EvidenceID']:x for x in audit['SceneEvidence']};evmap={x['EventID']:x['EvidenceID']for x in audit['SceneEvidence']};eventmap={x['event_id']:x for x in events};rules={r['RuleID']:r for r in RULES}
 for h in diag['Responses'][0]['Hotspots']:
  for a in h.get('CauseAssessments',[]):selection.append(dict(SourceKind='CandidateCause',SourceKey=a['AssessmentID'],Decision='Excluded',Reason='參考肇因本身及同類碰撞不是具體配置線索，不單獨產生可能問題。'))
  for ti,t in enumerate(h.get('DesignDecisionTrace',[])):
   for i,s in enumerate(t['Steps']):
    if s['Result']in ['Unknown','ControlNeedsCheck','GeometryHypothesis']:selection.append(dict(SourceKind='UnconfirmedDesignCondition',SourceKey=h['Hotspot']+':DESIGN:'+t['LegID']+':'+str(ti)+':'+str(i),Decision='Excluded',Reason='未知或缺少資料不是問題線索；有實際配置線索者由圖證問題合併處理。'))
  for i,x in enumerate(h['HotspotDiagnoses']):
   sourcekey=h['Hotspot']+':DIAGNOSIS:'+str(i);record=dict(SourceKind='Diagnosis',SourceKey=sourcekey,Decision='Excluded',Reason='只有碰撞路徑或類型，沒有可追溯的具體道路配置／操作線索。');selection.append(record)
   rid=x['RuleID'];family=RULE_FAMILY.get(rid);marking=None
   if not family and h['MainClassID']in ['MC06','MC08']:
    for candidate in review['Observations']:
     if candidate['LegID']not in x['TargetLegIDs']or candidate['Facts'].get('inner_straight_only_with_turn')is not True:continue
     matched=[sid for sid in candidate['SceneEvidenceIDs']if sid in proof and sid in x['EvidenceBasis']['SceneEvidenceIDs']and any(m.get('FromLegID')==candidate['LegID']for m in turning(eventmap[proof[sid]['EventID']],'left'))]
     if matched:marking=(candidate,matched);rid='G01';family='turn_marking';break
   if not family or not x.get('NextEvidence')or x.get('ConfirmedCause')is not None:continue
   support=x['EvidenceBasis']['SceneEvidenceIDs'];legs=x['TargetLegIDs']
   if not support or not legs or not all(s in proof and eventmap[proof[s]['EventID']].get('hotspot_id')==h['Hotspot']for s in support):record['Reason']='缺少可對應此熱區的原圖索引。';continue
   o=None;sf=None;positive=[];clue=None;facility=[]
   if rid=='G01':
    o,support=marking;clue=o['Observation'];facility=support;positive=['inner_straight_only_with_turn']
   elif rid in rules and x.get('DiagnosisTier')=='ExtendedDesignHypothesis':
    o=obs.get(x['EvidenceBasis'].get('ReviewObservationID'));r=rules[rid]
    if not o or o['LegID']not in legs or not all(o['Facts'].get(k)is True for k in r['Require'])or any(o['Facts'].get(k)is True for k in r['Block']):record['Reason']='必要的具體配置線索未成立，或存在阻擋條件。';continue
    scoped=subset([z for z in events if z.get('hotspot_id')==h['Hotspot']],o,r,evmap)
    if set(support)!={evmap[z['event_id']]for z in scoped}:record['Reason']='線索與事故通行帶／時期子群未能對上。';continue
    clue=o['Observation'];facility=o['SceneEvidenceIDs'];positive=r['Require']
   elif rid in SITE_TAGS:
    sf=sites.get(x['EvidenceBasis'].get('SiteFactID'))
    if not sf or sf['LegID']not in legs or not set(sf['Tags']).intersection(SITE_TAGS[rid]):record['Reason']='缺少同路肢的特定標線、寬度比較或分流線索。';continue
    clue=sf['ObservedStatement'];facility=support;positive=sorted(set(sf['Tags']).intersection(SITE_TAGS[rid]))
   else:continue
   if not clue or not facility or not all(s in proof for s in facility):record['Reason']='具體線索缺少可追溯原圖。';continue
   for lid in legs:
    if lid!=(o or sf)['LegID']:continue
    key=family+':'+lid;title,check=FAMILIES[family]
    item=items.setdefault(key,dict(ProblemKey=key,PossibleProblem=title,Status='ImageClueRequiresManualVerification',ConfirmedProblem=False,RelatedHotspots=[],RelatedLegIDs=[lid],Reasons=[],AvailableEvidence=[],EvidenceGaps=[],ManualChecks=[],RequiredData=[],ConfidenceLevels=[],Sources=[],SceneEvidenceIDs=[],Contexts=[]))
    context=next((z for z in item['Contexts']if z['Hotspot']==h['Hotspot']and z['LegID']==lid),None)
    if context is None:
     context=dict(Hotspot=h['Hotspot'],LegID=lid,Clues=[],InferenceBasis=[],StillUncertain=['圖面支持配置與路徑的空間關聯，尚未確認它造成碰撞的程度。'],ManualChecks=[check],SceneEvidenceIDs=[],SupportingSceneEvidenceIDs=[],Grounding=[],RuleIDs=[],IndependentCrashCounts=[]);item['Contexts'].append(context)
    ground=dict(Kind='DesignReview'if o else'SiteFact',ObservationID=o['ObservationID']if o else None,SiteFactID=sf['FactID']if sf else None,LegID=lid,DerivedRuleID=rid,PositiveFacts=positive,Observation=clue,FacilitySceneEvidenceIDs=facility,SupportingSceneEvidenceIDs=support,SourceKey=sourcekey,LaneScope=(o or sf).get('LaneScope'),TemporalScope=o.get('TemporalMatch')if o else'以原圖所示時期與通行帶為限；未確定與航照同日。')
    why='圖示續行功能與實際轉向路徑並存，可能涉及選道或管制適用性；箭頭適用車種、時段及合法轉向條件仍待確認。'if rid=='G01'else mechanism(x)
    need=check if rid=='G01'else x['NextEvidence']
    context['Grounding'].append(ground);context['RuleIDs']=distinct(context['RuleIDs']+[rid]);context['Clues']=distinct(context['Clues']+[clue]);context['InferenceBasis']=distinct(context['InferenceBasis']+[why]);context['StillUncertain']=distinct(context['StillUncertain']+[need]);context['ManualChecks']=distinct(context['ManualChecks']+[need]);context['SceneEvidenceIDs']=distinct(context['SceneEvidenceIDs']+facility);context['SupportingSceneEvidenceIDs']=distinct(context['SupportingSceneEvidenceIDs']+support);context['IndependentCrashCounts'].append(len({eventmap[proof[sid]['EventID']]['case_id']for sid in support})if rid=='G01'else x['EvidenceBasis']['IndependentCrashCount'])
    item['RelatedHotspots']=distinct(item['RelatedHotspots']+[h['Hotspot']]);item['ConfidenceLevels']=distinct(item['ConfidenceLevels']+['Low'if rid=='G01'else x['DiagnosisConfidence']]);item['Sources'].append(dict(SourceKind='ImageGroundedDiagnosis',SourceKey=sourcekey,Hotspot=h['Hotspot'],LegIDs=[lid],RuleID=rid));item['SceneEvidenceIDs']=distinct(item['SceneEvidenceIDs']+facility)
    for field,vals in [('Reasons',[why]),('AvailableEvidence',[clue]),('EvidenceGaps',context['StillUncertain']),('ManualChecks',[check,need]),('RequiredData',[need])]:item[field]=distinct(item[field]+vals)
   record.update(Decision='Retained',Reason='有同路肢、相應通行帶／時期的具體圖面線索及原圖索引。');eligible.append(sourcekey)
 # Width and crossing in the same shared band are one configuration problem.
 for key in list(items):
  if not key.startswith('wide_band:'):continue
  wide=items[key];near=items.get('near_crossing:'+wide['RelatedLegIDs'][0])
  if not near or not set(wide['RelatedHotspots'])<=set(near['RelatedHotspots']):continue
  near['PossibleProblem']='較寬共用通行帶內的轉向與續行可能交織';near['MergedFamilies']=['near_crossing','wide_band']
  for field in ['Reasons','AvailableEvidence','EvidenceGaps','ManualChecks','RequiredData','ConfidenceLevels','Sources','SceneEvidenceIDs']:
   for value in wide[field]:
    if value not in near[field]:near[field].append(value)
  for wc in wide['Contexts']:
   nc=next(c for c in near['Contexts']if c['Hotspot']==wc['Hotspot']and c['LegID']==wc['LegID'])
   for field in ['Clues','InferenceBasis','StillUncertain','ManualChecks','SceneEvidenceIDs','SupportingSceneEvidenceIDs','Grounding','RuleIDs','IndependentCrashCounts']:
    for value in wc[field]:
     if value not in nc[field]:nc[field].append(value)
  del items[key]
 rows=[]
 for i,item in enumerate(items.values(),1):
  item['PendingID']='P'+str(i).zfill(3);item['Confidence']='Low'if'Low'in item['ConfidenceLevels']else'Medium';rows.append(item)
 return dict(CaseID=diag['CaseID'],Version='v3',SelectionPolicy='image_clue_required_v3.2',ReviewUnit='依具體機制及原GIS路肢合併；各熱區保留獨立線索與推論',Items=rows,SourceCoverageKeys=eligible,ItemCount=len(rows),SourceCount=len(eligible),SelectionAudit=selection,ExcludedSourceCount=sum(x['Decision']=='Excluded'for x in selection))
