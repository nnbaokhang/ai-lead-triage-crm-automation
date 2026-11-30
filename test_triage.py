import tempfile,unittest
from pathlib import Path
from triage import Inquiry,Store,Providers,Ambiguous
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.s=Store(str(Path(t.name)/"db"))
    def inquiry(self,**kw):
        return Inquiry(**({"event_id":"test-1","source":"form","email":"buyer@example.com","message":"Enterprise pricing quote"}|kw))
    def test_duplicate(self):
        q=self.inquiry();self.assertTrue(self.s.enqueue(q));self.assertFalse(self.s.enqueue(q))
        with self.assertRaises(ValueError):self.s.enqueue(self.inquiry(message="Different"))
    def test_sales(self):
        self.s.enqueue(self.inquiry());self.s.process(Providers())
        r=self.s.list()[0];self.assertEqual(r["state"],"done");self.assertEqual(r["classification"]["intent"],"sales");self.assertEqual(r["alert_state"],"sent")
    def test_support(self):
        self.s.enqueue(self.inquiry(message="My app is not working"));self.s.process(Providers())
        self.assertEqual(self.s.list()[0]["classification"]["intent"],"support")
    def test_retry(self):
        class F(Providers):
            def crm(self,q,c):raise RuntimeError()
        self.s.enqueue(self.inquiry());self.s.process(F())
        self.assertEqual(self.s.list()[0]["state"],"retry")
        self.s.set("test-1",due=0);self.s.process(Providers())
        self.assertEqual(self.s.list()[0]["state"],"done")
    def test_ambiguous_alert(self):
        class F(Providers):
            def alert(self,q,c):raise Ambiguous()
        self.s.enqueue(self.inquiry());self.s.process(F())
        self.assertEqual(self.s.list()[0]["state"],"review")
        self.assertFalse(self.s.process(Providers()))
    def test_recovery(self):
        self.s.enqueue(self.inquiry());self.s.claim();self.s.set("test-1",alert_state="sending")
        self.s.recover();self.assertEqual(self.s.list()[0]["state"],"review")
if __name__=="__main__":unittest.main()
