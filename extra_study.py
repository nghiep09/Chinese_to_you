"""Practice focused on repeated errors, and a separate, unseen-example bank."""
from functools import lru_cache
from pathlib import Path
import json,random
from vocab_study import attempt
from vocab_navigation import level_key


def frequent(a,level=None):
    data=a.study.get("word_progress",{})
    rows=[k for k,v in data.items() if k in a.word_index.words and v.get("wrong",0)>=2
          and (not level or level_key(a.word_index.words[k][0])==level)]
    def rank(k):
        v=data[k]
        return (-v["wrong"],-v["wrong"]/max(1,v.get("attempts",0)),k)
    return sorted(rows,key=rank)


def record_extra(a,q,ok):
    if q.get("fresh"):return
    if q.get("format")=="word_meaning":
        if q.get("word_key") in a.word_index.words:
            attempt(a.study,q["word_key"],ok)
    if q["type"]=="match_pairs":
        for key,mark in zip(q.get("word_keys",[]),getattr(a,"pair_marks",[])):
            if key in a.word_index.words:
                attempt(a.study,key,mark)
        a.pair_marks=[]


def mistakes(a,level=None,page=0):
    from main import label,button,list_row
    from kivy.uix.boxlayout import BoxLayout
    from kivy.metrics import dp
    keys=frequent(a,level)
    data=a.study.get("word_progress",{})
    body=a.page("Từ hay sai",a.show_review,f"{level or 'Tất cả'} • {len(keys)} từ",catalog=True,active="practice")
    body.add_widget(label("Từ sai ít nhất 2 lần, xếp theo số lần sai. Mỗi cặp nối được tính riêng.",14))
    levels=list(dict.fromkeys(level_key(a.word_index.words[k][0]) for k in frequent(a)))
    if len(levels)>1 or level:
        from kivy.uix.gridlayout import GridLayout
        grid=GridLayout(cols=3,size_hint_y=None,spacing=dp(5))
        grid.bind(minimum_height=grid.setter("height"))
        for lv in [None]+sorted(levels):
            grid.add_widget(button(lv or "Tất cả",lambda _,x=lv:mistakes(a,x),level==lv))
        body.add_widget(grid)
    if not keys:
        body.add_widget(label("Chưa có từ sai lặp lại. Lịch sử luyện tập sẽ tự cập nhật ở đây.",15))
        body.add_widget(button("Học từ vựng",lambda *_:a.show_vocabulary(),True))
        return
    page=min(page,(len(keys)-1)//10)
    batch=keys[page*10:page*10+10]
    back=lambda:mistakes(a,level,page)
    def review(*_):
        rows=[]
        for key in batch:
            qs=[q for q in a.word_questions([key]) if q["type"]!="speak_repeat"]
            if qs:rows.append(random.choice(qs))
        a.start_quiz(rows,{"mistakes":True},back)
    body.add_widget(button(f"Luyện {len(batch)} từ trên trang này",review,True))
    body.add_widget(button("Ôn bằng Flashcard",lambda *_:a.start_flashcards(batch,back)))
    for k in batch:
        lesson,w=a.word_index.words[k]
        r=data[k]
        note=f"Sai {r['wrong']}/{r['attempts']} lượt • {level_key(lesson)} • {lesson['title']}"
        body.add_widget(list_row(w["hanzi"]+"  "+(w.get("pinyin","") if a.show_pinyin else ""),
            lambda _,key=k:a.show_word_detail(key,back),w["meaning"]+"\n"+note))
    if page:body.add_widget(button("Trang trước",lambda *_:mistakes(a,level,page-1)))
    if (page+1)*10<len(keys):body.add_widget(button("Trang sau",lambda *_:mistakes(a,level,page+1)))


@lru_cache(maxsize=1)
def fresh_bank():
    path=Path(__file__).parent/"assets"/"fresh_examples.json"
    return json.loads(path.read_text(encoding="utf8"))


def new_questions(level,last=None):
    bank=fresh_bank()[level]
    rows=[]
    for i,pair in enumerate(bank):
        available=[r for r in pair if r["zh"] not in (last or [])]
        rows.append(random.choice(available or pair))
    random.shuffle(rows)
    questions=[]
    for n,r in enumerate(rows):
        zh,vi,word=r["zh"],r["vi"],r["word"]
        row=dict(id=f"FRESH-{level}-{zh}",fresh=True,example=zh,meaning=vi)
        blank=zh.replace(word,"____",1)+"\n"+vi
        if n<6:
            row.update(type="multiple_choice",instruction="Chọn nghĩa của câu",question=zh,
                       answer=vi,difficulty="easy")
            pool=[x["vi"] for x in rows if x["vi"]!=vi]
        elif n<16:
            row.update(type="multiple_choice",instruction="Chọn từ điền vào chỗ trống",
                       question=blank,answer=word,difficulty="medium")
            pool=list(dict.fromkeys(x["word"] for x in rows if x["word"]!=word))
        else:
            row.update(type="fill_blank",instruction=f"Nhập phần còn thiếu ({len(word)} chữ Hán)",
                       question=blank,answer=word,difficulty="hard")
            pool=[]
        if pool:
            row["options"]=[row["answer"]]+random.sample(pool,3)
        questions.append(row)
    random.shuffle(questions)
    return questions


def review_examples(body,questions):
    from main import label,card,pinyin_text
    from grammar import correct
    wrong=[q for q in questions if not correct(q,q.get("given",""))]
    body.add_widget(label(f"Vận dụng · {len(questions)-len(wrong)}/{len(questions)} câu đúng",17,bold=True))
    for q in wrong:
        c=card("#FFF0ED")
        c.add_widget(pinyin_text(q["example"],19))
        c.add_widget(label(q["meaning"],15))
        c.add_widget(label("Bạn chọn: "+q.get("given",""),14))
        c.add_widget(label("Đáp án: "+q["answer"],15,bold=True))
        body.add_widget(c)
