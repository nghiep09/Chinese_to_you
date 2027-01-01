import unittest, json
from types import SimpleNamespace
from extra_study import new_questions, frequent, record_extra, fresh_bank
import sessions

class Study75(unittest.TestCase):
    def test_fresh(self):
        seen=set()
        for level in fresh_bank():
            prev=[]
            for _ in range(2):
                rows=new_questions(level,prev)
                prev=[q["example"] for q in rows]
                self.assertEqual([sum(q["difficulty"]==d for q in rows) for d in ("easy","medium","hard")],[6,10,4])
                for q in rows:
                    self.assertNotIn(q["example"],seen)
                    seen.add(q["example"])
                    if q.get("options"):
                        self.assertEqual(len(set(q["options"])),4)
                        self.assertIn(q["answer"],q["options"])
                    if q["difficulty"]!="easy":
                        self.assertEqual(q["question"].splitlines()[0].replace("____",q["answer"]),q["example"])
        self.assertEqual(len(seen),240)

    def test_pair_counts(self):
        a=SimpleNamespace(study={},word_index=SimpleNamespace(words=dict.fromkeys("abcdef")))
        for i in range(2):
            a.pair_marks=[True]*5+[False]
            record_extra(a,dict(type="match_pairs",word_keys=list("abcdef")),False)
            self.assertEqual(frequent(a),["f"] if i else [])

    def test_resume(self):
        a=SimpleNamespace(study={},persist_study=lambda:None)
        sessions.put(a,"quiz",4,20,draft=dict(text="中文"))
        sessions.put(a,"listen",2,10)
        a.study=json.loads(json.dumps(a.study))
        self.assertEqual(sessions.pending(a),["listen","quiz"])
        sessions.clear(a,"listen")
        self.assertEqual(sessions.slots(a)["quiz"]["draft"]["text"],"中文")
