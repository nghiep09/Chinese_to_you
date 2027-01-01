"""Small JSON snapshots stored atomically with the scores they describe."""
from collections import Counter
import time
import logging
from checkpoints import Track, vocab_track

NAMES={"quiz":"Bài tập","listen":"Luyện nghe","flash":"Flashcard","speak":"Phát âm",
       "scene":"Hội thoại","tone":"Thanh điệu","timed":"Thi có giờ",
       "exam":"Kiểm tra","errors":"Từ hay sai"}

def slots(a):
    return a.study.setdefault("sessions75",{})

def put(a,k,pos,size,**data):
    slots(a)[k]=dict(at=time.time_ns(),pos=pos,size=size,**data)
    a.persist_study()

def clear(a,k):
    if slots(a).pop(k,None) is not None:
        a.persist_study()

def pending(a):
    return sorted((k for k in slots(a) if k in NAMES),key=lambda k:slots(a)[k]["at"],reverse=True)

def title(a,k):
    d=slots(a)[k]
    n=d['pos']+int(not d.get("graded"))
    return f"{NAMES[k]} · {n}/{d['size']}"

def track_data(session):
    if not session:return None
    t,i,*rest=session
    return [t.kind,t.level,i,*rest]

def unpack(a,data):
    if not data:return None
    k,l,i,*rest=data
    return (Track(a,k,l),i,*rest)

def quiz_slot(a):
    lesson=a.quiz_lesson or {}
    return next((k for key,k in [('checkpoint','exam'),('mistakes','errors')] if lesson.get(key)),'quiz')

def quiz(a,graded=False):
    info=a.quiz_lesson or {}
    meta={k:info[k] for k in ("id","score_group","mistakes") if k in info}
    for k in ("checkpoint","remedial"):
        if k in info:meta[k]=track_data(info[k])
    tr=a.word_quiz_tracker
    tracker={k:dict(getattr(tr,k)) for k in ("remaining","totals","errors","skips")}
    put(a,quiz_slot(a),a.quiz_index,len(a.quiz),rows=a.quiz,meta=meta,score=a.quiz_score,
        skipped=a.quiz_skipped,wrong=a.quiz_wrong,tracker=tracker,graded=graded,history=a.answer_history,
        draft={} if graded else a.current_draft)

def draft(a,**kw):
    if not a.quiz_locked:
        a.current_draft.update(kw)
        quiz(a)

def listen(a,graded=False):
    put(a,"listen",a.listening_index,len(a.listening_data),rows=a.listening_data,
        session=track_data(getattr(a,"checkpoint_audio",None)),graded=graded,
        level=a.listening_level,kind=a.listening_kind,dialogue=getattr(a,"listening_dialogue_id",None),
        score=a.listening_score,answer=a.listening_answer,tokens=a.listening_tokens,
        text=a.listen_input.text if a.listen_input is not None else "")

def flash(a):
    put(a,"flash",a.flash_pos,len(a.flash_keys),keys=a.flash_keys,
        counts=dict(a.flash_counts),revealed=a.flash_revealed)

def speak(a,graded=False):
    put(a,"speak",a.speak_index,len(a.speak_items),rows=a.speak_items,mode=a.speak_mode,
        level=a.speak_level,score=a.speak_points,graded=graded)

def scene(c):
    put(c.app,"scene",c.index,len(c.lines),level=c.level,lesson=c.lesson["id"],
        stage=c.stage,role=c.role,scores=c.scores)

def timed(a):
    e=a._exam
    put(a,"timed",e["position"],len(e["questions"]),exam=e,
        expires=time.time()+e["deadline"]-time.monotonic())

def hydrate_timer(a):
    d=slots(a).get("timed")
    if d and not a._exam:
        e=d["exam"].copy()
        for k in ("answers","choices"):
            e[k]={int(i):v for i,v in e[k].items()}
        e["deadline"]=time.monotonic()+d["expires"]-time.time()
        a._exam=e

def menu(a):
    from main import button,label
    body=a.page("Học tiếp",a.show_home,"Các hoạt động đang làm",catalog=True)
    for k in pending(a):
        body.add_widget(button(title(a,k),lambda _,key=k:resume(a,key),True))
    body.add_widget(label("Mỗi mục lưu lần làm gần nhất. Bắt đầu lượt mới cùng mục sẽ thay thế lượt cũ.",13))

def resume(a,k):
    try:
        return restore(a,k,slots(a)[k])
    except (KeyError,IndexError,TypeError,ValueError,StopIteration):
        logging.exception("Incompatible session")
        a.show_home()
        a.message("Không thể mở lại","Dữ liệu bài đã thay đổi. Hãy bắt đầu lượt mới.")

def restore(a,k,d):
    i=d["pos"]
    if k=="timed":
        hydrate_timer(a)
        return a.render_exam()
    if k=="flash":
        a.flash_keys=d["keys"]
        a.flash_pos=i
        a.flash_counts=Counter({int(n):v for n,v in d["counts"].items()})
        a.flash_back=a.show_flashcards
        a.flash_revealed=d["revealed"]
        return a.render_flashcard()
    if k=="scene":
        from conversations import Conversation
        item=next(x for x in a.scenes[d["level"]] if x["id"]==d["lesson"])
        c=Conversation(a,d["level"],item)
        c.index,c.role,c.stage,c.scores=i,d["role"],d["stage"],d["scores"]
        c.page("Nghe hội thoại",lambda:a.scene_list(c.level))
        if c.stage=="practice":
            c.saved_body=None
            return c.advance()
        if c.stage=="done":return c.listen_done()
        return c.play(len(c.lines),c.listen_done)
    if k=="tone":
        a._tone_items,a._tone_pos,a._tone_score=d["rows"],i,d["score"]
        if d.get("graded"):return a.next_tone()
        a._tone_draft=d.get("choice")
        return a.tone_question()
    if k=="speak":
        a.speak_mode,a.speak_level,a.speak_items=d["mode"],d["level"],d["rows"]
        a.speak_index,a.speak_points=i,d["score"]
        if d.get("graded"):return a.next_speak_card()
        return a.show_speak_card()
    if k=="listen":
        a.listening_data,a.listening_index,a.listening_score=d["rows"],i,d["score"]
        a.listening_kind,a.listening_level,a.listening_dialogue_id=d["kind"],d["level"],d["dialogue"]
        a.checkpoint_audio=unpack(a,d["session"])
        if d["graded"]:return a.next_listening()
        a.show_listening_card()
        if d["answer"]:a.set_listen_answer(d["answer"])
        if d["text"] and a.listen_input is not None:a.listen_input.text=d["text"]
        for n in d["tokens"]:a.pick_listen_token(n)
        return
    a.answer_history={int(n):v for n,v in d.get("history",{}).items()}
    a.quiz,a.quiz_index,a.quiz_score=d["rows"],i,d["score"]
    a.quiz_wrong,a.quiz_skipped=d["wrong"],d["skipped"]
    meta=d["meta"].copy()
    back=a.show_review
    for key in ("checkpoint","remedial"):
        if key in meta:
            meta[key]=unpack(a,meta[key])
            t,j=meta[key]
            back=lambda *_:t.menu(j)
    if k=="errors":
        from extra_study import mistakes
        back=lambda *_:mistakes(a)
    elif "id" in meta:
        if meta.get("score_group")=="app_vocab_best":
            back=lambda *_:a.app_vocab_lesson(meta["id"])
        else:
            for lv in a.grammar["levels"]:
                for item in lv["lessons"]:
                    if item["id"]==meta["id"]:
                        back=lambda *_,l=item,g=lv:a.show_lesson(l,g)
    elif not meta:
        wk=a.word_index.questions.get(a.quiz[0]["id"])
        if wk:back=lambda *_:a.app_vocab_lesson(a.word_index.words[wk][0]["id"])
    a.quiz_lesson,a.quiz_back=meta or None,back
    a.track_quiz_start(a.quiz)
    for name in ("remaining","totals","errors","skips"):
        setattr(a.word_quiz_tracker,name,Counter(d["tracker"][name]))
    if d["graded"]:
        a.quiz_locked=True
        return a.advance_quiz()
    a._restore_draft=d["draft"]
    a.render_quiz()
