"""Publish reusable evidence requirements; no case-specific expert answers."""
from pathlib import Path
import json,shutil,html
from extended_inference import RULES
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent if ROOT.name=='program' else ROOT/'delivery'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def esc(v):return html.escape(str(v))
d=OUT/'inference_rules'
for ext in ['json','html']:
 p=d/('baseline_v2_inference_rules.'+ext)
 if not p.exists():shutil.copy2(d/('inference_rules.'+ext),p)
base=read(d/'baseline_v2_inference_rules.json');ref=read(d/'collision_cause_reference/collision_causes.json')
policy={
 'Unit':'整體熱區；車道／時期子群須明示，不以個案結論代替熱區診斷',
 'Origin':'主分類及實際通路啟動候選機制，必要條件逐項查證，不照抄原案例專家答案',
 'Observation':'原事故圖可見箭頭、分隔、待轉格、尺寸、施工或管制；指北針、航照及原GIS路肢交叉核對',
 'Unknown':'未畫、遮蔽、不完整或時間不一致一律未知，不等同不存在',
 'LeftDecisionTree':['確認專用左轉帶或確定的直左共用帶','專用帶存在→量測正／負偏移、等待位置及對向視線','共用帶→查同帶選道／等待競合及合法轉向需求，不重複列未偏心','設有專用帶不代表有偏心；未偏心亦不充分證明造成事故','續查導引、儲車、漸變、出口承接、管制、時相及需求；不以靜態圖判時制不足'],
 'Scope':'設施與實際同路肢、同車道、同時期通路須相合；不將內側設施套用外側轉向。施工只套用有施工證據的子群',
 'CounterEvidence':'已有導引不能寫完全無導引；已有左轉道不能寫整個入口缺專用道；有管制須先核對合法條件；T字規則須先確認T字',
 'Confidence':{'Medium':'至少兩件不同事故支持相應路徑且圖證可追溯；因果仍未確認','Low':'單一獨立事故子群、候選定位、時期或機制證據較有限','NotAssessed':'僅列於待查表，未成立可診斷問題'},
 'Cause':'所有ConfirmedCause為null，沒有動態驗證不宣稱已確認肇因',
 'Count':'依case_id去重；一件事故的多次接觸不當多件',
 'Geometry':'沿用已驗證的v2熱區與原GIS路肢；設計檢查GeoJSON是熱區索引，不是測繪設計範圍',
 'Glyph':'共用圖元19類27例；只允許平移、正等比縮放及旋轉，PDF為0度，保留圖元與方向資料'
}
v=dict(Version='v3',Policy=policy,ManualReferenceRules=ref['rules'],OperationalExtensionRules=RULES,BaseV2Rules=base['Rules'],SourceDistinction='ManualReferenceRules為原資料原文；OperationalExtensionRules為本次推論的可操作查證規則，不冒稱手冊逐字規定。',ManualFile='collision_cause_reference/collision_causes.json',BaseV2File='baseline_v2_inference_rules.json')
write(d/'inference_rules.json',v)
rows=''.join('<tr><td>'+r['RuleID']+'</td><td>'+esc(r['ProblemText'])+'</td><td>'+esc(', '.join(r['MainClasses']))+'</td><td>'+esc(', '.join(r['Require']))+'</td><td>'+esc(', '.join(r['Block'])or'無')+'</td><td>'+esc(r['Scope'])+'</td><td>'+esc(r['Mechanism'])+'</td><td>'+esc(r['Next'])+'</td></tr>'for r in RULES)
manual=''.join('<tr><td>'+r['id']+'</td><td>'+esc(r['group'])+'／'+esc(r.get('subtype',''))+'</td><td>'+esc(r['candidate_cause'])+'</td><td>'+esc(r['mechanism'])+'</td><td>'+esc(r['required_evidence'])+'</td><td>'+esc(r['printed_pages'])+'</td></tr>'for r in ref['rules'])
page='<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>v3 推論規則與查證流程</title><style>body{font:16px/1.8 Microsoft JhengHei,sans-serif;margin:24px;color:#17324d}main{max-width:1500px;margin:auto}.scroll{overflow:auto}table{border-collapse:collapse;width:100%}th,td{padding:10px;border:1px solid #bdcbd9;min-width:100px;vertical-align:top}th{background:#17324d;color:white}input{padding:10px;width:80%}.hide{display:none}</style><main><h1>v3 推論規則與查證流程</h1><p>41條手冊候選肇因 · 10條圖證條件式延伸規則 · '+str(len(base['Rules']))+'條保留的v2抽象規則</p><p><a href="../index.html">案例總覽</a> · <a href="inference_rules.json">完整規則JSON</a> · <a href="collision_cause_reference/collision_causes.html">原肇因參考</a> · <a href="baseline_v2_inference_rules.html">v2規則快照</a></p><ol>'+''.join('<li><b>'+esc(k)+'</b>：'+esc('；'.join(v)if isinstance(v,list)else json.dumps(v,ensure_ascii=False)if isinstance(v,dict)else v)+'</li>'for k,v in policy.items())+'</ol><label>搜尋規則<input id="q" placeholder="左轉、偏心、視線、施工"></label><h2>可操作的延伸規則</h2><p>以下為本次的證據閘門與機制推論；不是原手冊的逐字規定。必要事實必須明確為true；unknown不視為false。阻擋條件成立或適用通路不符就不啟動。</p><div class="scroll"><table><thead><tr><th>ID</th><th>問題</th><th>主類</th><th>必要事實</th><th>阻擋條件</th><th>適用範圍</th><th>可能機制</th><th>下一步證據</th></tr></thead><tbody>'+rows+'</tbody></table></div><h2>41條候選肇因與證據需求</h2><p>以下保留參考資料；候選肇因必須經圖證查核。時相、視線、車速及操作的動態條件無法僅由靜態圖確認。</p><div class="scroll"><table><thead><tr><th>ID</th><th>碰撞次型</th><th>候選肇因</th><th>機制</th><th>必要查證</th><th>手冊頁</th></tr></thead><tbody>'+manual+'</tbody></table></div><script>q.oninput=()=>document.querySelectorAll("tbody tr").forEach(r=>r.classList.toggle("hide",!r.textContent.toLowerCase().includes(q.value.toLowerCase())))</script></main></html>'
(d/'inference_rules.html').write_text(page,encoding='utf-8')
print('KNOWLEDGE',len(ref['rules']),len(RULES),len(base['Rules']))
