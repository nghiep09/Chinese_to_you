"""Feedback stays in the question. Review is read-only and never resubmits."""
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
import feedback

def review(body,record):
    from main import label,card,pinyin_text
    q,given,answer,ok=record
    c=card()
    c.add_widget(pinyin_text(q,19))
    if given:
        c.add_widget(label("Bạn trả lời",13))
        c.add_widget(pinyin_text(str(given),17))
    if answer is None:
        c.add_widget(label("Xem đáp án sau khi nộp bài.",14))
        body.add_widget(c)
        return
    c.add_widget(label("Đã bỏ qua" if ok is None else "Chính xác" if ok else "Chưa chính xác",15))
    body.add_widget(c)
    right=card("#D8F8E1")
    right.add_widget(label("Đáp án đúng",13))
    right.add_widget(pinyin_text(str(answer),18))
    body.add_widget(right)

def navigation(body,i,history,on_next=None):
    from main import button,label,vertical
    # Insert above the bottom navigation, outside the scrollable content.
    scroll=body.parent
    outer=scroll.parent
    old=getattr(outer,"answer_bar",None)
    if old is not None:outer.remove_widget(old)
    if not i and not on_next:return
    bar=BoxLayout(size_hint_y=None,height=dp(49),spacing=dp(9))
    outer.answer_bar=bar
    outer.add_widget(bar,index=outer.children.index(scroll))
    original=outer.children[outer.children.index(scroll)+1]
    position=i
    saved=scroll.scroll_y
    def show(n):
        nonlocal position,saved
        if position==i:
            saved=scroll.scroll_y
        position=n
        idx=outer.children.index(bar)+1
        outer.remove_widget(outer.children[idx])
        outer.remove_widget(outer.children[idx])
        if n==i:
            outer.add_widget(original,index=idx)
            outer.add_widget(scroll,index=idx)
            scroll.scroll_y=saved
        else:
            head=label(f"Câu {n+1}  ·  Xem lại",19,bold=True)
            view=ScrollView(do_scroll_x=False)
            content=vertical()
            view.add_widget(content)
            outer.add_widget(head,index=idx)
            outer.add_widget(view,index=idx)
            review(content,history[n])
        draw()
    def draw():
        bar.clear_widgets()
        if position>0 and position-1 in history:
            bar.add_widget(button("Trở lại",lambda *_:show(position-1)))
        else:bar.add_widget(Widget())
        if position<i:
            bar.add_widget(button("Tiếp tục",lambda *_:show(position+1),True))
        elif on_next:
            def forward(b):
                if b.disabled or not bar.parent or not outer.parent:return
                b.disabled=True
                on_next()
            bar.add_widget(button("Tiếp tục",forward,True))
        else:bar.add_widget(Widget())
    draw()

def remove(w):
    if w.parent:w.parent.remove_widget(w)

def show(a,q,ok,given,score=None):
    from main import button,label,card,pinyin_text
    from display_controls import voiced
    body=a.quiz_body
    remove(a.quiz_check)
    if q["type"]=="speak_repeat":remove(a.quiz_skip)
    if a.quiz_buttons:
        feedback.answers(a.quiz_buttons,given,q["answer"],ok)
        body.add_widget(label("✓ Chính xác!" if ok else "Đáp án đúng · "+q["answer"],15))
    else:
        box=card()
        if not ok:
            b=button("×   "+given,lambda *_:None)
            feedback.pulse(b,False)
            box.add_widget(b)
        good=button("✓   "+q["answer"],lambda *_:None)
        feedback.pulse(good,True)
        box.add_widget(good)
        if score is not None:box.add_widget(label(f"Mức khớp chữ Hán · {score}/100",15))
        if q.get("audioText"):
            box.add_widget(voiced(pinyin_text(q["audioText"],18),a.speaker(q["audioText"])))
        body.add_widget(box)
        Clock.schedule_once(lambda dt:setattr(body.parent,"scroll_y",0) if body.parent else None,.1)
    if q.get("explanation"):body.add_widget(pinyin_text(q["explanation"],14))
    navigation(body,a.quiz_index,a.answer_history,a.advance_quiz)

def history(a,name,rows,i):
    key="_trail_"+name
    if getattr(a,key,None) is not rows:
        setattr(a,key,rows)
        setattr(a,key+"_answers",{})
    return getattr(a,key+"_answers")

def panel_result(body,panel,i,trail,action):
    body.add_widget(panel)
    navigation(body,i,trail,action)
    Clock.schedule_once(lambda dt:setattr(body.parent,"scroll_y",0) if body.parent else None,.1)
