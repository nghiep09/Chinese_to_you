"""Blueprints for checkpoint exams. Difficulty is relative within a level."""
import random
from collections import defaultdict
from hashlib import sha1
from vocab_navigation import EXERCISE_TYPES

VOCAB = ("vocab","company","other")
TYPES = ("match_pairs","word_meaning",*EXERCISE_TYPES)
LESSON = (3,3,3,3,3,3,2)
FINAL = (8,7,7,7,7,7,7)


def matching(words, focus=None):
    pool=list(words)
    random.shuffle(pool)
    if focus is not None:
        pool.insert(0,focus)
    pairs=[]
    ids={}
    chinese, vietnamese=set(),set()
    for w in pool:
        h,v=w["hanzi"].strip(),w["meaning"].strip()
        if not h or not v or h in chinese or v.casefold() in vietnamese:
            continue
        pairs.append((h,v))
        ids[h]=getattr(w,"stable_id",None)
        chinese.add(h)
        vietnamese.add(v.casefold())
        if len(pairs)==6:
            break
    if len(pairs)<6:
        return None
    random.shuffle(pairs)
    answer="\n".join(h+" → "+v for h,v in pairs)
    return dict(id="PAIR-"+sha1(repr(sorted(pairs)).encode()).hexdigest()[:16],
                type="match_pairs",question="Nối 6 cặp Trung – Việt",word_keys=[ids[h] for h,v in pairs],pairs=pairs,answer=answer)


def complexity(q):
    if q["type"]=="match_pairs":
        return sum(3*len(h)+len(v) for h,v in q["pairs"])
    return (len(q.get("audio_text") or q.get("audioText") or q["question"])
            +len(q["answer"])+2*len(q.get("tokens",[])))


def graded(rows):
    random.shuffle(rows)
    rows.sort(key=complexity)
    n=len(rows)
    for i,q in enumerate(rows):
        q["difficulty"]="easy" if i<round(.30*n) else "medium" if i<round(.80*n) else "hard"
    random.shuffle(rows)
    return rows


def plan(kind,items,index,previous=None):
    final=index is None
    applied=[]
    if final and kind=="vocab":
        from vocab_navigation import level_key
        from extra_study import new_questions
        applied=new_questions(level_key(items[0]),previous)
        for q in applied:
            q["format"]="application"
    lessons=random.sample(items,min(len(items),60)) if final else [items[index]]
    pools=defaultdict(list)
    words=[]
    for l in lessons:
        if kind=="grammar":
            for q in l["exercises"]:
                pools[q["type"]].append((q,l["id"]))
        else:
            for w in l["words"]:
                words.append(w)
                for q in w["exercises"]:
                    pools[q["type"]].append((q,l["id"]))
                pools["word_meaning"].append((dict(type="multiple_choice",question="Chọn nghĩa của "+w["hanzi"],
                    word_key=getattr(w,"stable_id",None),answer=w["meaning"],id="MEAN-"+l["id"]+"-"+w["hanzi"]),l["id"]))
    if kind=="grammar":
        specs=list(zip(EXERCISE_TYPES,[10 if final else 4]*5))
    else:
        specs=list(zip(TYPES,(5,5,4,4,4,4,4) if applied else FINAL if final else LESSON))
        for _ in range(50):
            q=matching(random.sample(words,min(20,len(words))))
            if q:
                pools["match_pairs"].append((q,None))
    # Allocate easy/medium/hard slots across formats using a shuffled quota deck.
    n=sum(c for _,c in specs)
    deck=[0]*round(.30*n)+[1]*(round(.80*n)-round(.30*n))+[2]*(n-round(.80*n))
    random.shuffle(deck)
    result=[]
    used=set()
    visits=defaultdict(int)
    for fmt,count in specs:
        candidates=pools[fmt]
        random.shuffle(candidates)
        candidates.sort(key=lambda pair:complexity(pair[0]))
        m=len(candidates)
        for _ in range(count):
            band=deck.pop()
            left,right=[0,int(.3*m),int(.8*m),m][band:band+2]
            def signature(q):
                return q["id"] if fmt=="match_pairs" else (fmt,q["question"],q["answer"])
            def pick(rows):
                eligible=[p for p in rows if signature(p[0]) not in used]
                if not eligible:
                    return None
                least=min(visits[src] for _,src in eligible)
                return random.choice([p for p in eligible if visits[p[1]]==least])
            pair=pick(candidates[left:right]) or pick(candidates)
            if not pair:
                raise ValueError("Chưa đủ câu hỏi khác nhau cho dạng "+fmt)
            q,src=pair
            visits[src]+=1
            used.add(signature(q))
            q=dict(q,format=fmt,difficulty=("easy","medium","hard")[band])
            if fmt=="word_meaning":
                alternatives=list(dict.fromkeys(w["meaning"] for w in words if w["meaning"]!=q["answer"]))
                q["options"]=[q["answer"]]+random.sample(alternatives,min(3,len(alternatives)))
            result.append(q)
    random.shuffle(result)
    return result+applied
