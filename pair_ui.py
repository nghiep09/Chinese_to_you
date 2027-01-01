"""Tap either column, then its partner. One-to-one links can be edited until submission."""
import sessions

import random
from kivy.graphics import Color,Line
from kivy.metrics import dp,sp
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import get_color_from_hex as rgb
from kivy.clock import Clock
import feedback


def show_pairs(app,body,q):
    from main import button,label
    body.spacing=dp(4)
    pairs=q["pairs"]
    order=list(range(6))
    while any(i==v for i,v in enumerate(order)):
        random.shuffle(order)
    order=app.current_draft.get("order",order)
    from course_cards import txt
    status=BoxLayout(size_hint_y=None,height=dp(26))
    status.add_widget(txt("Trung  •  Việt",15,"#1B2938",26,bold=True))
    counter=txt("",14,"#08785F",26,"right",True)
    status.add_widget(counter)
    body.add_widget(status)
    tip=txt("Chạm hai ô để nối. Chạm lại để sửa.",12,"#526578",22)
    body.add_widget(tip)
    grid=BoxLayout(orientation="vertical",spacing=dp(5),size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    buttons=[[],[]]
    links=dict(app.current_draft.get("links",[]))
    pending=[tuple(v) for v in app.current_draft.get("pending",[])]
    graded=False
    lines=[]
    inks=[]
    with grid.canvas.after:
        for shade in ("#128564","#3976CF","#B66520","#8856BB","#B54060","#138199"):
            inks.append(Color(*rgb(shade)))
            lines.append(Line(width=dp(1.2)))
    def draw(*_):
        for i,line in enumerate(lines):
            if i in links and not graded:
                a,b=buttons[0][i],buttons[1][links[i]]
                line.points=[a.right,a.center_y,b.x,b.center_y]
            else:
                line.points=[0,0,0,0]
    redraw=Clock.create_trigger(draw,0)
    def update():
        for col,side in enumerate(buttons):
            for i,b in enumerate(side):
                selected=(col,i) in pending
                linked=i in (links if col==0 else links.values())
                b.background_color=rgb("#FFE2A7" if selected else feedback.SELECTED if linked else "#F3F4F6")
                b.color=rgb("#203342")
        sessions.draft(app,links=list(links.items()),pending=list(pending),order=order)
        counter.text=f"Đã nối {len(links)}/6"
        tip.text=("Đúng cả 6 cặp được 1 điểm." if len(links)==6 else
                  "Chọn ô ở cột còn lại." if pending else "Chạm hai ô để nối. Chạm lại để sửa.")
        submit.disabled=len(links)!=6
        submit.text="Kiểm tra đáp án" if not submit.disabled else f"Còn {6-len(links)} cặp"
        reset.disabled=not links and not pending
        draw()
    def tap(col,i):
        if app.quiz_locked:
            return
        if (col,i) in pending:
            pending.clear()
        else:
            if col==0:
                links.pop(i,None)
            else:
                for j in list(links):
                    if links[j]==i:
                        del links[j]
            if pending and pending[0][0]!=col:
                j=pending.pop()[1]
                a,b=(j,i) if col else (i,j)
                links[a]=b
            else:
                pending[:]=[(col,i)]
        update()
    for i in range(6):
        row=BoxLayout(size_hint_y=None,spacing=dp(34))
        for col,text in enumerate((pairs[i][0],pairs[order[i]][1])):
            b=button(text,lambda _,c=col,n=i:tap(c,n))
            b.font_size=sp(17 if col==0 else 14)
            b.bind(pos=redraw,size=redraw)
            buttons[col].append(b)
            row.add_widget(b)
        def size(*_,r=row):
            r.height=max(w.height for w in r.children)
        for b in row.children:
            b.bind(height=size)
        size()
        grid.add_widget(row)
    body.add_widget(grid)
    def reveal(marks):
        nonlocal graded
        graded=True
        grid.canvas.after.clear()
        from kivy.animation import Animation
        counter.text=f"Đúng {sum(marks)}/6"
        tip.text="Tất cả các cặp đều đúng!" if all(marks) else "Cặp màu đỏ cần sửa. Xem đáp án bên dưới."
        for j,ok in enumerate(marks):
            inks[j].rgba=rgb("#31A879" if ok else "#DB394A")
            for b in (buttons[0][j],buttons[1][links[j]]):
                b.text=("✓ " if ok else "× ")+str(j+1)+" · "+b.text
                b.background_color=rgb("#C7F5D6" if ok else "#FFD6D9")
                b.color=rgb("#086440" if ok else "#94152C")
                if not ok:
                    pulse=Animation(background_color=rgb("#FF8592"),d=.32)+Animation(background_color=rgb("#FFD6D9"),d=.36)
                    (pulse+Animation(background_color=rgb("#FF8592"),d=.32)+Animation(background_color=rgb("#FFD6D9"),d=.36)).start(b)
        actions.clear_widgets()
        if not all(marks):
            correction=label("\n".join(h+"  →  "+v for (h,v),ok in zip(pairs,marks) if not ok),15)
            body.add_widget(correction)
            body.remove_widget(actions)
            body.add_widget(actions)
        import inline78
        body.remove_widget(actions)
        inline78.navigation(app.quiz_body,app.quiz_index,app.answer_history,app.advance_quiz)

    app.reveal_pairs=reveal
    def check(*_):
        if app.quiz_locked or len(links)!=6:
            return
        correct=sum(order[links[j]]==j for j in range(6))
        app.pair_marks=[order[links[j]]==j for j in range(6)]
        app.quiz_answer=q["answer"] if correct==6 else f"Đúng {correct}/6 cặp"
        app.submit_quiz()
    submit=button("Kiểm tra đáp án",check,True)
    app.quiz_check=submit
    def clear(*_):
        if not app.quiz_locked:
            links.clear()
            pending.clear()
            update()
    reset=button("Nối lại",clear)
    reset.size_hint_x=.58
    actions=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(6))
    for b in (reset,submit):
        b.background_disabled_normal=b.background_normal
        b.disabled_color=rgb("#53616B")
        actions.add_widget(b)
    submit.bind(disabled=lambda w,v:setattr(w,"background_color",rgb("#E9EDF1" if v else "#C51B35")))
    body.add_widget(actions)
    update()
    Clock.schedule_once(draw,0)
