import unittest,json,copy
from pathlib import Path
from grounded_pending import build_pending
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent if ROOT.name=='program'else ROOT/'delivery'
def inputs(c):
 d=OUT/c.capitalize()
 def read(n):return json.loads((d/n).read_text(encoding='utf-8-sig'))
 return [read(c+'_diagnosis.json'),read(c+'_design_review.json'),read(c+'_facts.json'),read(c+'_evidence_audit.json'),[f['properties']for f in read(c+'_all_contact_events.geojson')['features']]]
class ClueGate(unittest.TestCase):
 def test_reference_candidates_cannot_create_problem(self):
  args=inputs('case060');before=build_pending(*args);args[0]['Responses'][0]['Hotspots'][0]['CauseAssessments'].append({'AssessmentID':'H1_UNSUPPORTED_REFERENCE'});after=build_pending(*args);self.assertEqual(before['Items'],after['Items'])
 def test_unknown_design_alone_is_not_a_clue(self):
  args=inputs('case060');args[0]['Responses'][0]['Hotspots'][0]['HotspotDiagnoses']=[];args[0]['Responses'][0]['Hotspots'][0]['DesignDecisionTrace']=[{'LegID':'S','Steps':[{'Result':'Unknown'}]}];self.assertEqual(build_pending(*args)['Items'],[])
 def test_missing_positive_facts_blocks_extension(self):
  args=inputs('case060');args[1]['Observations'][0]['Facts']={};self.assertEqual(build_pending(*args)['Items'],[])
 def test_missing_source_image_index_blocks_extension(self):
  args=inputs('case060');args[1]['Observations'][0]['SceneEvidenceIDs']=[];self.assertEqual(build_pending(*args)['Items'],[])
 def test_wrong_leg_blocks_extension(self):
  args=inputs('case060');args[1]['Observations'][0]['LegID']='N';self.assertEqual(build_pending(*args)['Items'],[])
 def test_same_mechanism_is_merged_but_contexts_preserved(self):
  r=build_pending(*inputs('case030'));self.assertEqual(r['ItemCount'],1);self.assertEqual(len(r['Items'][0]['Sources']),3);self.assertEqual(set(r['Items'][0]['RelatedHotspots']),{'H1','H2'})
 def test_width_and_crossing_in_same_band_are_merged(self):
  r=build_pending(*inputs('case002'));self.assertEqual(r['ItemCount'],1);self.assertEqual(set(r['Items'][0]['MergedFamilies']),{'wide_band','near_crossing'});self.assertEqual(len(r['Items'][0]['Contexts'][0]['Grounding']),2)
 def test_turn_marking_requires_left_turn_on_the_same_image(self):
  args=inputs('case021');self.assertEqual(build_pending(*args)['ItemCount'],1);args[1]['Observations'][0]['SceneEvidenceIDs']=['E0003'];self.assertEqual(build_pending(*args)['Items'],[])
if __name__=='__main__':unittest.main()
