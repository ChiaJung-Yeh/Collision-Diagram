"""Reusable v3 inference: facts and actual routes only, no case answer lookup."""
import re,copy
def origin(m):return m.get('FromLegID') or m.get('AdjacentLegID') or m.get('AdjacentTargetLegID')
def turning(e,side):
 out=[]
 for m in e['Movements']:
  a,b=m.get('IncomingBearingDeg'),m.get('OutgoingBearingDeg')
  delta=((b-a+180)%360-180) if a is not None and b is not None else None
  if delta is not None and ((side=='left' and -175<delta<-40)or(side=='right' and 40<delta<175)):out.append(m)
 if out:return out
 if side=='left' and e.get('MainClassID')=='MC08':
  ref=e.get('ReferenceParty')or e.get('TemplateRoleAssignment',{}).get('reference_party')
  if ref:return [m for m in e['Movements']if m['ActorID']!=ref]
 if side=='right':return [m for m in e['Movements']if m.get('TargetKind')or m.get('IntendedCoreDestination')]
 return []
def unique(es):return len({e['case_id']for e in es})
def candidate_rules(h,events):
 main=h['MainClassID'];sids={e.get('SymbolID')for e in events};txt=' '.join(e.get('SceneObservation','')for e in events)
 ids={'MC01':[23],'MC03':[12,15],'MC04':[11,21],'MC05':[22],'MC06':list(range(6,12)),'MC07':list(range(1,6)),'MC08':list(range(12,20)),'MC09':list(range(37,41)),'MC10':[24],'NONPDF_PED':[41]}.get(main,[])
 if main=='MC02':
  if 'S07'in sids:ids +=[20,21,25]
  if sids.intersection({'S03','S04','S05','S06'}):ids +=[26,27,30,31,32,33,36]
  if '倒車'in txt:ids +=[29]
  if re.search('臨停|路邊停|停放',txt):ids +=[34,35]
 if sids.intersection({'S13','S15'}):ids +=[28]
 return [f'C{i:02}'for i in sorted(set(ids))]

# These are operational deductions, not verbatim handbook rules. Missing facts
# never satisfy a false/absence predicate. Rule IDs are independent of case IDs.
RULES=[
 dict(RuleID='X01',ProblemID='Problem_02',ProblemText='缺乏左轉專用道（已確認直左共用帶）',MainClasses=['MC06','MC08'],Require=['shared_left'],Block=['exclusive_left','turn_control_caption'],Manual=['C07','C15','C28'],Mechanism='左轉準備與直行通行共用已確認的接近帶，等待或選道不能在此帶內完全分離；轉向車再穿越同向／對向通路，可能使轉向準備與穿越衝突串聯。此為共用功能與熱區的可能關聯，未證實左轉停等或暴露時間增加。',Next='核對事故年車道配置、左轉合法條件、排隊與等待位置；比較分設左轉帶及其儲車長度的可行性。',Scope='inner_left'),
 dict(RuleID='X02',ProblemID='Problem_03',ProblemText='左轉彎車道無偏心設計（需幾何及視線支持）',MainClasses=['MC08'],Require=['exclusive_left','nonpositive_offset_measured','sight_envelope_blocked'],Block=[],Manual=['C12','C15'],Mechanism='已量測的非正偏移等待位置與已確認遮擋視線相吻合，可能使左轉者較晚看見對向續行車。未偏心本身不充分，必須同時有等待位置與視線證據。',Next='現地眼高視線測繪與同步錄影，確認車種、遮擋持續時間與實際間隙。',Scope='inner_left'),
 dict(RuleID='X03',ProblemID='Other_partial_left_separation',ProblemText='左轉專用道旁的直左共用帶仍有路徑競合',MainClasses=['MC06'],Require=['exclusive_left','shared_left'],Block=[],Manual=['C07','C11'],Mechanism='已有僅左轉通路，但相鄰直左共用帶仍讓左轉與續行在並行位置分離；故設有專用道不能排除此共用帶的橫向競合，也不能把整個入口標成完全缺專用道。',Next='核對各車種允許行向、共用帶是否需改為專用、左轉導引與出口承接。',Scope='inner_left'),
 dict(RuleID='X04',ProblemID='Problem_08',ProblemText='右轉未分離（已確認直右共用帶）',MainClasses=['MC07'],Require=['shared_right'],Block=[],Manual=['C01','C03','C28'],Mechanism='轉向與續行使用同一接近帶，轉角分離位置同時要處理旁側掃掠及前後減速差；若右轉從較內位置起始，還會跨越外側續行通路。這支持檢查靠右與分流條件，不認定駕駛未注意或實際起步相位。',Next='逐車種核對轉向起點、允許行向、右轉排隊及減速序列，評估提前分流。',Scope='right'),
 dict(RuleID='X05',ProblemID='Problem_09',ProblemText='快慢分流與右轉跨帶交織',MainClasses=['MC07'],Require=['separated_outer_band'],Block=[],Manual=['C02','C04'],Mechanism='快慢／機車通路已有分隔，而內側轉向曲線在分隔端橫越外側續行通路；可能使提前靠右與保持車種分流的要求難以同時滿足。圖示路徑支持空間矛盾，同步放行與合法管制尚未知。',Next='核對分隔端開口、禁轉條件、兩通路放行及右轉導入位置；不能僅因分隔存在要求拆除。',Scope='right'),
 dict(RuleID='X06',ProblemID='Other_workzone_turn_crossing',ProblemText='施工封閉下轉向導入與外側續行通路交織',MainClasses=['MC07'],Require=['construction_forced_inner'],Block=[],Manual=['C02','C20'],Mechanism='圖示封閉／交通錐壓縮原接近路徑，轉向車改由內側進入轉角，再跨仍開放的外側續行通路；施工交通維持的轉向導入可能與機車通路不相容。此機制只適用有施工圖證的時期子群。',Next='取得同時期交維圖與交通錄影，核對封閉階段、車種分流、提前轉向預告及替代導入。',Scope='reviewed_events'),
 dict(RuleID='X07',ProblemID='Other_waitbox_access_crossing',ProblemText='進入待轉格的導入路徑跨越續行通路',MainClasses=['MC02','MC07'],Require=['core_entry_crossing'],Block=[],Manual=['C03','C20'],Mechanism='格的目的位置與接近車道不在同一續行延長線，入格須橫越相鄰續行通路，形成近端交織。這支持核對待轉格導入與預先選道安排，尚不足證明上游預告缺失或駕駛停錯位置。',Next='補完整上游標線及入格錄影，比較提早分流、導引起點與待轉格可達性。',Scope='reviewed_events'),
 dict(RuleID='X08',ProblemID='Other_curb_operation_overlap',ProblemText='路側停靠操作與外側通行空間重疊',MainClasses=['MC02'],Require=['curb_stopping_overlap'],Block=[],Manual=['C25','C27'],Mechanism='圖註的停靠意圖／位置與同帶續行車接觸相連，支持查核近端停靠操作導致的橫向占用或減速。未有停車格尺寸、車輛占用時序，不能進一步判停車格過多或公車站過近。',Next='補同時期路側占用錄影與有效寬度，確認是停靠操作、靜止占用或其他車流減速。',Scope='reviewed_events'),
 dict(RuleID='X09',ProblemID='Other_core_wait_exposure',ProblemText='核心待轉起步位置與穿越通路相接',MainClasses=['MC08','MC09','MC06'],Require=['core_wait_overlap'],Block=[],Manual=['C39','C40'],Mechanism='待轉格邊緣／起步線緊接穿越通路，未完成離格或轉向便進入交會空間；空間配置可能使通行先後的容錯較小。這不是已證明欠缺庇護或早開，仍須核對掃掠範圍與放行時序。',Next='測待轉格、前緣及車隊容量，疊合實際轉彎掃掠與同步燈號，再判需移格、庇護或時序調整。',Scope='reviewed_events'),
 dict(RuleID='X10',ProblemID='Other_destination_crosswalk_conflict',ProblemText='轉向出口與行人穿越通路交會',MainClasses=['NONPDF_PED'],Require=['pedestrian_crossing_overlap'],Block=[],Manual=['C41'],Mechanism='轉向車抵達目的側時仍需跨行穿線，顯示出口轉向與行人穿越共享空間；可優先查轉向速度、可見性及放行重疊。沒有行人步速與燈號資料，不認定行人綠燈太短。',Next='同步行人／車輛燈號及軌跡、轉彎車速、眼高視線與穿越時間。',Scope='reviewed_events')
]

def subset(events,obs,rule,evmap):
 leg=obs['LegID'];scope=rule['Scope'];proof=set(obs['SceneEvidenceIDs']);out=[]
 for e in events:
  if scope=='reviewed_events':
   if evmap[e['event_id']]in proof:out.append(e)
   continue
  ts=turning(e,'left'if scope=='inner_left'else'right')
  for m in ts:
   if origin(m)!=leg:continue
   if scope=='inner_left':
    lane=str(m.get('Lane')or'');nums=re.findall(r'\d+',lane);allowed=obs.get('LaneScope')or['1']
    if nums:
     if nums[0] not in allowed:continue
    elif not (('內側'in lane and allowed==['1'])or '共用'in lane or evmap[e['event_id']]in proof):continue
   out.append(e);break
 return out

def assessment(h,events,observations,manual,evmap):
 out=[];facts={}
 for o in observations:
  for k,v in o['Facts'].items():
   if v is True:facts[k]=True
 for cid in candidate_rules(h,events):
  r=manual[cid];support=[];counter=[]
  for o in observations:
   if (cid in ['C07','C15','C28']and o['Facts'].get('shared_left'))or(cid in ['C01','C03','C28']and o['Facts'].get('shared_right'))or(cid in ['C02','C04']and o['Facts'].get('separated_outer_band'))or(cid in ['C20','C02']and o['Facts'].get('construction_forced_inner'))or(cid in ['C25','C27']and o['Facts'].get('curb_stopping_overlap'))or(cid=='C39'and o['Facts'].get('core_wait_overlap'))or(cid=='C40'and o['Facts'].get('core_wait_overlap')and o['Facts'].get('t_junction')):support.append(o)
   if cid in ['C17','C40'] and not o['Facts'].get('t_junction'):counter.append('本條另以T字路型為適用前提；目前未確認該前提，不因待轉格存在便套用T字路口肇因。')
   if cid in ['C08','C16','C21']and o['Facts'].get('guidance_present'):counter.append('已見導引，排除「完全無導引」；完整性、清晰度與連續性仍待查。')
   if cid=='C13'and o['Facts'].get('protected_phase_caption'):counter.append('有圖面記左轉保護時相，排除全無保護的直接推定；事故時放行組合仍未知。')
   if cid=='C15'and o['Facts'].get('exclusive_left'):counter.append('已見左轉專用道，排除整個入口缺專用道；儲車、漸變與偏心仍須分項檢查。')
   if cid in ['C06','C15']and o['Facts'].get('turn_control_caption'):counter.append('存在時段／車種轉向管制，未核實前不能把轉向需求當作一般合法允許需求。')
  state='PartialGeometryEvidence'if support else 'NeedsEvidence'
  sids=sorted({i for o in support for i in o['SceneEvidenceIDs']})
  out.append(dict(AssessmentID=h['Hotspot']+'_'+cid,ReferenceRuleID=cid,CollisionSubtype=r['group']+'／'+r.get('subtype',''),CandidateCause=r['candidate_cause'],ReferenceMechanism=r['mechanism'],Status=state,StatusLabel='部分空間條件支持；完整肇因待驗證'if support else'尚待圖證／動態資料，不列缺失',ConfirmedCause=None,TargetLegIDs=sorted({o['LegID']for o in support if o['LegID']}),SupportedObservations=[dict(ObservationID=o['ObservationID'],Observation=o['Observation'],SceneEvidenceIDs=o['SceneEvidenceIDs'])for o in support],CounterEvidence=list(dict.fromkeys(counter)),UnknownEvidence=[r['required_evidence']],NextEvidence=r['required_evidence'],DiagnosisLogic=f'【啟動理由】本熱區以實際路徑及細圖元對照「{r["group"]}」的候選機制，不改變10主類熱區。'+('【可見部分】'+'；'.join(o['Observation']for o in support)if support else'【圖證界限】目前圖證未涵蓋此肇因必要的全部幾何／動態條件。')+('【反證／限制】'+'；'.join(dict.fromkeys(counter))if counter else'')+f'【仍須查證】{r["required_evidence"]}；因此不把手冊候選原因當作已確認事故肇因。',DiagnosisConfidence='Low'if support else'NotAssessed',Source=dict(ReferenceFile='inference_rules/collision_cause_reference/collision_causes.json',PrintedPages=r['printed_pages'],PDFPages=r['pdf_pages'],SourceLevel=r['source_level']),EvidenceBasis=dict(SceneEvidenceIDs=sids,AerialEvidenceID='AERIAL')))
 return out

def left_branch(h,observations):
 if h['MainClassID']not in ['MC06','MC08']:return []
 out=[]
 for o in observations:
  f=o['Facts'];yes=f.get('exclusive_left')is True;shared=f.get('shared_left')is True
  state='Present'if yes else('SharedBandConfirmed'if shared else'Unknown')
  steps=[dict(Check='左轉專用道',Result=state,Evidence=o['Observation'],ObservationID=o['ObservationID'])]
  if yes:
   measured=f.get('nonpositive_offset_measured')is True
   steps +=[dict(Check='偏心／正負偏移',Result='NonPositiveMeasured'if measured else'Unknown',Evidence='須有同一時期兩側等待帶、對向續行通路及橫向位置測繪；專用道存在不代表已偏心，也不代表未偏心。'),dict(Check='等待位置與對向視線',Result='Supported'if f.get('sight_envelope_blocked')else'Unknown',Evidence='缺駕駛眼高與車輛遮擋時間序列，不由空拍判左轉視距不足。')]
  elif shared:steps +=[dict(Check='缺專用功能的關聯',Result='ControlNeedsCheck'if f.get('turn_control_caption')else'GeometryHypothesis',Evidence='只就已確認共用帶推論轉向準備與續行競合；不外推全上游與所有車道。'),dict(Check='偏心／正負偏移',Result='NotApplicableToConfirmedSharedBand',Evidence='尚未確認獨立專用帶，不將無專用道與專用道未偏心重複列缺失。')]
  else:steps +=[dict(Check='偏心／正負偏移',Result='Unknown',Evidence='專用功能未確認，先補完整箭頭與車道邊界，未知不取代否。')]
  steps +=[dict(Check='導引配置',Result='Present'if f.get('guidance_present')else'Unknown',Evidence='已見導引者不可稱全無；未畫或遮蔽者保留未知。'),dict(Check='時相／清道／需求',Result='Unknown',Evidence='表頭時相類別不是逐秒事故燈號；需另查需求、放行組合與清道。')]
  out.append(dict(LegID=o['LegID'],Steps=steps,ConfirmedCause=None))
 return out

def extend_hotspot(h,events,review,manual,evmap,case):
 legs={l['LegID']for l in h['LegDiagnoses']};observations=[o for o in review['Observations']if o['LegID']in legs]
 h['CauseAssessments']=assessment(h,events,observations,manual,evmap);h['DesignDecisionTrace']=left_branch(h,observations);h['ExtensionReviewObservations']=[o['ObservationID']for o in observations]
 additions=[];gate=[]
 for o in observations:
  for r in RULES:
   if h['MainClassID']not in r['MainClasses']:continue
   missing=[k for k in r['Require']if o['Facts'].get(k)is not True];blocked=[k for k in r['Block']if o['Facts'].get(k)is True]
   es=subset(events,o,r,evmap);gate.append(dict(RuleID=r['RuleID'],ObservationID=o['ObservationID'],MissingFacts=missing,BlockingFacts=blocked,EligibleContactCount=len(es),Fired=not missing and not blocked and bool(es)))
   if missing or blocked or not es:continue
   ids=sorted({evmap[e['event_id']]for e in es});refs=[manual[k]for k in r['Manual']if k in manual];count=unique(es);conf='Medium'if count>=2 and len({e['case_id']for e in es if not e.get('CandidateEvidence')})>=2 else'Low'
   routes=sorted({(m.get('FromCarriagewayFeatureID')or'核心起點')+' → '+(m.get('ToCarriagewayFeatureID')or'核心目的')for e in es for m in e['Movements']})
   logic=f'【整體熱區】{h["CaseCount"]}件事故疊合形成{h["MainClass"]}熱區，本項僅適用其中{count}件的相應通行帶／時期子群。【圖證觀察】{o["Observation"]}【延伸推論】{r["Mechanism"]}【路肢歸屬】{o["LegID"]}，依既有GIS路肢；動線：'+ '；'.join(routes)+f'。【替代解釋】實際間隙、號誌放行、駕駛行為及其他車流仍可影響碰撞；現有圖證未排除。【必要查證】{r["Next"]}【信心界限】設施觀察來自圖面，因果關聯未確認；航照未保證同事故日期，不認定時制不足或視距不符標準。'
   additions.append(dict(RuleID=r['RuleID'],ProblemID=r['ProblemID'],ProblemText=r['ProblemText'],ProblemLabelFamily='Other'if r['ProblemID'].startswith('Other')else'leg_problem.csv',OtherExplanation=r['Mechanism']if r['ProblemID'].startswith('Other')else None,DiagnosisTier='ExtendedDesignHypothesis',DiagnosisStatus='圖證支持的可能配置問題',DiagnosisScope='相應車道／時期子群；不是已確認肇因',DiagnosisLogic=logic,DiagnosisConfidence=conf,ConfidenceReason=f'{count}件不同事故的對應路徑，設施觀察另由明列原圖索引支持；缺動態因果驗證。',ConfirmedCause=None,TargetLegIDs=[o['LegID']],RequiredFacts=r['Require'],ObservedEvidence=[dict(Observation=o['Observation'],ObservationID=o['ObservationID'],SceneEvidenceIDs=o['SceneEvidenceIDs'],LegIDs=[o['LegID']])],EvidenceBasis=dict(AuditFile=case+'_evidence_audit.json',DesignReviewFile=case+'_design_review.json',SceneEvidenceIDs=ids,FacilitySceneEvidenceIDs=o['SceneEvidenceIDs'],AerialEvidenceID='AERIAL',IndependentCrashCount=count,DirectEvidenceCrashCount=unique([e for e in es if not e.get('CandidateEvidence')]),ReviewObservationID=o['ObservationID']),AggregatePathContext=routes,ObservedRoadwayContext=[o['Observation']],CounterEvidenceOrAlternatives=['尚未排除號誌、間隙、車種及個別操作因素'],NextEvidence=r['Next'],ManualReferences=[dict(RuleID=x['id'],PrintedPages=x['printed_pages'],PDFPages=x['pdf_pages'])for x in refs]))
 h['ExtensionRuleAudit']=gate
 # Enrich matching existing problems rather than count them twice.
 ds=copy.deepcopy(h['HotspotDiagnoses'])
 for d in ds:d['DiagnosisTier']='ObservedConflictOrV2Geometry';d['ConfirmedCause']=None
 for d in additions:
  prior=next((x for x in ds if x['ProblemID']==d['ProblemID']and x['TargetLegIDs']==d['TargetLegIDs']),None)
  if prior:ds.remove(prior);d['BaseDiagnosisLogic']=prior['DiagnosisLogic']
  ds.append(d)
 h['HotspotDiagnoses']=ds;h['ExtendedDiagnosisCount']=len(additions)
 for l in h['LegDiagnoses']:
  l['Diagnoses']=[d for d in ds if l['LegID']in d['TargetLegIDs']];assert l['Diagnoses']
  l['DiagnosisLogic']='\n'.join(d['DiagnosisLogic']for d in l['Diagnoses']);l['DiagnosisConfidence']='Medium'if any(d['DiagnosisConfidence']=='Medium'for d in l['Diagnoses'])else'Low'
 for m in h['Directions']:
  lid=m.get('FromLegID')or m.get('AdjacentLegID')or m.get('AdjacentTargetLegID')
  m['Diagnoses']=[d for d in ds if lid in d['TargetLegIDs']or(d['RuleID']=='P_merge'and m.get('ToLegID')in d['TargetLegIDs'])]
 h['DiagnosisLogic']='\n'.join(d['DiagnosisLogic']for d in ds);h['ExtendedInferenceMethod']='候選肇因 → 必要圖證 → 反證／未知 → 子群機制 → 原GIS路肢 → 待查與信心'
 return h
