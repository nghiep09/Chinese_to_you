import json
import unittest
from collections import Counter
from checkpoints import ASSETS, exam
from exam_plan import TYPES
from vocab_navigation import EXERCISE_TYPES

class BlueprintTests(unittest.TestCase):
    def test_vocabulary(self):
        lessons=json.loads((ASSETS/"vocab"/"HSK1.json").read_text(encoding="utf8"))
        for i,counts,levels in [(0,[3,3,3,3,3,3,2],[6,10,4]),(None,[5,5,4,4,4,4,4],[15,25,10])]:
            rows=exam("vocab",lessons,i)
            self.assertEqual(Counter(q["format"] for q in rows),dict(zip(TYPES,counts)) | ({"application":20} if i is None else {}))
            self.assertEqual(Counter(q["difficulty"] for q in rows),dict(zip(["easy","medium","hard"],levels)))
            for q in rows:
                if q["type"]=="match_pairs":
                    self.assertEqual(len(q["pairs"]),6)
                    for side in zip(*q["pairs"]):
                        self.assertEqual(len(set(side)),6)

    def test_grammar(self):
        data=json.loads((ASSETS/"grammar.json").read_text(encoding="utf8"))
        for level in data["levels"]:
            self.assertEqual(Counter(q["type"] for q in exam("grammar",level["lessons"])),
                             dict.fromkeys(EXERCISE_TYPES,10))
