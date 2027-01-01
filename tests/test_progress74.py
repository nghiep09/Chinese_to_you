import unittest
from types import SimpleNamespace
from checkpoints import vocab_completion,Track
from vocab_study import validate_progress

class ProgressSummary(unittest.TestCase):
    def test_summary(self):
        lessons=[dict(id=f"HSK1-L{i:02}") for i in range(1,5)]
        app=SimpleNamespace(study={},vocab_lessons=lessons)
        t=Track(app,"vocab","HSK1")
        t.scores[t.key(0)]=79
        self.assertEqual(vocab_completion(app,lessons),0)
        t.scores[t.key(0)]=80
        self.assertEqual(vocab_completion(app,lessons),25)
        t.scores[t.key(None)]=80
        self.assertEqual(vocab_completion(app,lessons),100)
        self.assertNotIn(t.key(1),t.scores)

    def test_bad_checkpoint_backup(self):
        with self.assertRaises(ValueError):
            validate_progress({"best":{},"checkpoint_best":{"vocab|HSK1|final":101}})
