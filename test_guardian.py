import unittest
from guardian import diagnose
from benchmark import fixtures,score
class GuardianTest(unittest.TestCase):
    def test_unseen_synthetic(self):
        m,_=score(*fixtures(42,90));self.assertEqual(m["fp"],0);self.assertEqual(m["fn"],0);self.assertEqual(m["root_accuracy"],1)
    def test_unknown(self):
        self.assertEqual(diagnose({"steps":[{"name":"read"}]})["verdict"],"unknown")
    def test_same_name_not_implicit_retry(self):
        r={"steps":[{"id":"1","name":"read","status":"error"},{"id":"2","name":"read","status":"ok"}]}
        self.assertEqual(diagnose(r)["root_step"],"1")
    def test_divergence(self):
        good={"steps":[{"name":"verify","status":"ok"}]}
        bad={"steps":[{"name":"verify","status":"error"}]}
        self.assertEqual(diagnose(bad,good)["divergence"]["type"],"status/evidence")
    def test_sequence_change_not_failure_by_itself(self):
        good={"steps":[{"name":"verify","status":"ok"}]}
        bad={"steps":[{"name":"other","status":"ok"},{"name":"verify","status":"ok"}]}
        self.assertEqual(diagnose(bad,good)["verdict"],"no_failure_detected")
        self.assertIsNotNone(diagnose(bad,good)["divergence"])
    def test_duplicate_id(self):
        with self.assertRaises(ValueError): diagnose({"steps":[{"id":"x","name":"a"},{"id":"x","name":"b"}]})
    def test_retries_group(self):
        r={"steps":[{"name":"a","status":"error","attributes":{"retry_group":"a"}},
                    {"name":"a","status":"error","attributes":{"retry_group":"a"}},
                    {"name":"a","status":"ok","attributes":{"retry_group":"a"}}]}
        self.assertEqual(diagnose(r)["verdict"],"no_failure_detected")
if __name__=="__main__": unittest.main()
