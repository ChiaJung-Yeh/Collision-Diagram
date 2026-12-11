import unittest
from extended_inference import subset,RULES,unique,assessment
class EvidenceGates(unittest.TestCase):
 def setUp(self):
  self.o=dict(LegID='N',LaneScope=['1'],SceneEvidenceIDs=['E1'],Facts={})
  self.r=RULES[0];self.e=dict(event_id='a',case_id='one',Movements=[dict(FromLegID='N',IncomingBearingDeg=180,OutgoingBearingDeg=90,Lane='第1車道')])
 def test_same_leg(self):
  self.o['LegID']='S';self.assertEqual(subset([self.e],self.o,self.r,{'a':'E1'}),[])
 def test_explicit_outer_lane_not_overridden_by_proof(self):
  self.e['Movements'][0]['Lane']='第2車道';self.assertEqual(subset([self.e],self.o,self.r,{'a':'E1'}),[])
 def test_same_inner_lane(self):self.assertEqual(len(subset([self.e],self.o,self.r,{'a':'E1'})),1)
 def test_construction_epoch(self):
  e=dict(self.e,event_id='b');self.assertEqual(subset([self.e,e],self.o,RULES[5],{'a':'E1','b':'E2'}),[self.e])
 def test_contacts_not_crashes(self):self.assertEqual(unique([self.e,dict(self.e,event_id='b')]),1)
 def test_offset_requires_visibility(self):self.assertEqual(set(RULES[1]['Require']),{'exclusive_left','nonpositive_offset_measured','sight_envelope_blocked'})
 def test_unknown_not_absence(self):self.assertTrue(any(self.o['Facts'].get(k)is not True for k in self.r['Require']))
 def test_exclusive_blocks_missing_lane(self):self.assertIn('exclusive_left',self.r['Block'])
 def test_turn_control_blocks_missing_lane(self):self.assertIn('turn_control_caption',self.r['Block'])
 def test_rules_have_no_case_lookup(self):self.assertNotIn('case0',str(RULES))
 def test_t_rule_does_not_fire_without_t(self):
  self.o.update(ObservationID='V1',Observation='待轉格',Facts={'core_wait_overlap':True})
  m={f'C{i:02}':dict(id=f'C{i:02}',group='g',candidate_cause='c',mechanism='m',required_evidence='e',printed_pages='1',pdf_pages=[1],source_level='reference') for i in range(37,41)}
  a=assessment(dict(Hotspot='H1',MainClassID='MC09'),[dict(self.e,SymbolID='S18')],[self.o],m,{'a':'E1'})
  self.assertEqual(next(x for x in a if x['ReferenceRuleID']=='C40')['Status'],'NeedsEvidence')
if __name__=='__main__':unittest.main()
