from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.metrics import dp,sp
from kivy.utils import get_color_from_hex as rgb
from course_cards import panel,Tap,txt,fixed,Ring,progress_color
from vocab_study import daily_stats,due_words
from extra_study import frequent,mistakes
from display_controls import voiced
from pinyin_lookup import to_pinyin,has_hanzi
from main import card,button,label,pinyin_text
RED="#BF1736"
BLUE="#3167BE"
GREEN="#078062"
GRAY="#606775"
INK="#192335"
PINK="#FFF0F2"
MINT="#E8FBF4"
WHITE="#FFFFFF"
BEIGE="#F8F8F5"

def line(h=44):
    return BoxLayout(size_hint_y=None,height=dp(h),spacing=dp(7))

def grid(n):
    w=GridLayout(cols=n,size_hint_y=None,spacing=dp(8))
    w.bind(minimum_height=w.setter("height"))
    return w

def section(body,title,accent=RED,count=""):
    w=line(25)
    w.add_widget(fixed("",10,WHITE,4,17,accent,2))
    w.add_widget(txt(title,16,INK,25,bold=True))
    if count:w.add_widget(fixed(count,12,GRAY,57,25))
    body.add_widget(w)

def item(parent,glyph,title,detail,action,accent=RED,tint=PINK,badge="",compact=False):
    w=panel(Tap(orientation="vertical" if compact else "horizontal",padding=dp(10),spacing=dp(5),size_hint_y=None,height=dp(116 if compact else 75)),PINK if glyph=="错" else WHITE,16)
    w.bind(on_release=lambda *_:action())
    top=line(35) if compact else w
    top.add_widget(fixed(glyph,19,accent,35,35,tint,10))
    if compact:
        top.add_widget(Widget())
        w.add_widget(top)
    words=BoxLayout(orientation="vertical",size_hint_y=None,height=dp(51),pos_hint={"center_y":.5})
    words.add_widget(txt(title,14 if compact else 15,INK,23,bold=True))
    sub=txt(detail,11.5,GRAY,28)
    sub.shorten=False
    words.add_widget(sub)
    w.add_widget(words)
    top.add_widget(fixed(badge or "›",11 if badge else 20,WHITE if badge else GRAY,54 if badge else 17,25,accent if badge else None,12))
    parent.add_widget(w)

def practice(a):
    body=a.page("Luyện tập",a.show_home,"Rèn kỹ năng và củng cố từ vựng",active="practice",catalog=True)
    due=due_words(a.study,a.word_index)
    hero=card(RED)
    hero.add_widget(txt("ƯU TIÊN HÔM NAY",11,WHITE,19,bold=True))
    hero.add_widget(txt("Ôn tập thông minh",21,WHITE,31,bold=True))
    desc=label(f"Bạn có {len(due)} từ đến hạn theo lịch ôn tập ngắt quãng." if due else "Chưa có từ đến hạn. Bạn có thể ôn lại các câu từng làm sai.",14)
    desc.color=rgb(WHITE)
    hero.add_widget(desc)
    b=button(f"Ôn {len(due)} từ đến hạn ngay  ›" if due else "Mở danh sách ôn tập  ›",lambda *_:a.start_flashcards(due,a.open_dashboard_practice) if due else a.show_review())
    b.background_color=rgb(WHITE)
    b.color=rgb(RED)
    hero.add_widget(b)
    body.add_widget(hero)
    section(body,"Từ vựng & Ghi nhớ",RED,"4 mục")
    n=len(frequent(a))
    item(body,"错","Từ hay sai","Luyện lại từ hay nhầm" if n else "Bạn đang làm tốt!",lambda:mistakes(a),badge=f"{n} từ")
    item(body,"词","Từ vựng và ghép từ","Ghép nghĩa, điền từ và cụm từ",a.show_vocabulary,BLUE,"#EDF4FF")
    item(body,"卡","Flashcard","Lật thẻ ghi nhớ nhanh",a.show_flashcards,"#8152C3","#F6F1FF")
    item(body,"查","Từ điển offline","Tra cứu Hán tự, pinyin và nghĩa",a.show_dictionary,GREEN,MINT)
    section(body,"Kỹ năng Nghe – Nói – Viết",BLUE,"4 mục")
    g=grid(2)
    for args in [("听","Luyện nghe","Nghe hiểu và trả lời",a.open_listening,GREEN,MINT),("音","Phát âm","Thu âm và nhận diện",a.open_pronunciation,"#BB6F15","#FFF6E9"),("调","Luyện thanh điệu","4 thanh và biến điệu",a.show_tones,"#8152C3","#F6F1FF"),("写","Luyện viết chữ Hán","Thứ tự nét và mô phỏng",a.show_writing,BLUE,"#EDF4FF")]:
        item(g,*args,compact=True)
    body.add_widget(g)
    section(body,"Luyện thi chứng chỉ","#EE952C")
    item(body,"试","Thi luyện HSK","Đề mô phỏng theo cấp độ",a.show_exam,"#AA6217","#FFF7EE","HSK 1–6")

def profile(a):
    from home_redesign import surface
    st=daily_stats(a.study,a.word_index)
    learned=sum(a.vocab_key(e) in a.study["vocab"] for e in a.entries)
    done=sum(a.study["best"].get(l["id"],0)>=80 for l in a.lessons())
    points=sum(a.study["best"].values())+10*learned
    body=a.page("Hồ sơ học tập",a.show_home,active="profile",catalog=True)
    hero=card(RED)
    for left,right,size in [("TIẾN ĐỘ HÔM NAY",str(st["streak"])+" ngày liên tiếp",13),(f'{st["today"]} / {st["goal"]} từ',f"{points} điểm tích lũy",21)]:
        row=line(33)
        row.add_widget(txt(left,size,WHITE,33,bold=True))
        row.add_widget(txt(right,12,WHITE,33,"right"))
        hero.add_widget(row)
    frac=min(1,st["today"]/max(1,st["goal"]))
    bar=surface(line(9),"#E46479",5)
    bar.spacing=0
    bar.add_widget(surface(Widget(size_hint_x=frac),WHITE,5))
    bar.add_widget(Widget(size_hint_x=1-frac))
    hero.add_widget(bar)
    hero.add_widget(txt("Đã đạt mục tiêu hôm nay!" if frac==1 else f'Còn {st["goal"]-st["today"]} từ để đạt mục tiêu',13,WHITE,22))
    body.add_widget(hero)
    for title,n,data in [("Từ vựng",3,[("词","Từ đã học",st["studied"],BLUE),("记","Từ đã nhớ",st["remembered"],GREEN),("错","Từ cần ôn",st["due"],RED)]),("Nội dung & Ôn tập",2,[("表","Từ Excel đã học",learned,GREEN),("语","Bài ngữ pháp hoàn thành",done,"#7440B4"),("问","Câu trong danh sách ôn tập",len(a.study["review"]),"#AB620A"),("星","Điểm tích lũy",points,RED)])]:
        section(body,title,RED if n==3 else BLUE)
        g=grid(n)
        for glyph,name,value,accent in data:
            c=panel(BoxLayout(orientation="vertical",padding=dp(10),size_hint_y=None,height=dp(110)))
            c.add_widget(txt(glyph,15,accent,22,bold=True))
            c.add_widget(txt(str(value),22,INK,33,bold=True))
            sub=txt(name,12,GRAY,35)
            sub.shorten=False
            c.add_widget(sub)
            g.add_widget(c)
        body.add_widget(g)
    c=card()
    c.add_widget(txt("Mục tiêu số từ / ngày",16,INK,26,bold=True))
    def set_goal(v):
        scroll=body.parent.scroll_y
        a.study["daily_goal"]=max(1,min(500,v))
        a.persist_study()
        new=profile(a)
        new.parent.scroll_y=scroll
    row=line(50)
    for text,delta in [("−",-1),(str(st["goal"]),0),("+",1)]:
        b=button(text,lambda _,d=delta:set_goal(st["goal"]+d))
        if not delta:b.size_hint_x=3
        row.add_widget(b)
    c.add_widget(row)
    row=line(50)
    for v in [10,15,20,30]:row.add_widget(button(str(v),lambda _,n=v:set_goal(n),v==st["goal"]))
    c.add_widget(row)
    body.add_widget(c)
    body.add_widget(button("Ôn tập thông minh",lambda *_:a.show_review(),True))
    item(body,"图","Thống kê chi tiết","Xem tiến độ và lịch sử học",a.show_statistics,BLUE,"#EDF4FF")
    item(body,"云","Sao lưu và khôi phục","Quản lý dữ liệu học tập",a.show_backup,GREEN,MINT)
    item(body,"表","Bộ từ Excel / cá nhân","Quản lý danh sách từ tự nhập",a.show_personal_vocabulary)
    return body

def segments(body,i,total):
    bar=line(6)
    bar.spacing=dp(4 if total<=15 else 1)
    for j in range(min(total,50)):
        pos=i if total<=50 else int(i*50/total)
        bar.add_widget(panel(Widget(),RED if j==pos else "#EC7D91" if j<pos else "#E7E5E0",3))
    body.add_widget(bar)

def prompt(a,c,q,title,exam):
    t=q["type"]
    audio=q.get("audioText","")
    heading=label(title.upper(),13,bold=True)
    heading.color=rgb(GRAY)
    if audio and (t=="multiple_choice" or (t=="fill_blank" and not exam)):
        heading=voiced(heading,a.speaker(audio))
    c.add_widget(heading)
    block=card(BEIGE,12)
    text,*rest=q["question"].split("\n",1)
    if t=="fill_blank":text=text.replace("____","  [ ? ]  ")
    if t in ("vi_to_zh","reorder"):block.add_widget(txt("译   CÂU CẦN DỊCH",12,RED,20,bold=True))
    w=pinyin_text(text,26 if has_hanzi(text) else 19,known=q.get("pinyin") if text==audio else None)
    block.add_widget(voiced(w,a.speaker(text)) if t=="zh_to_vi" else w)
    if rest:block.add_widget(pinyin_text(rest[0],15))
    if t=="speak_repeat" and q.get("meaning"):block.add_widget(label(q["meaning"],15))
    c.add_widget(block)

def entry(a,c,q,exam):
    field=a.quiz_input
    row=line(29)
    row.add_widget(txt("Bản dịch của bạn" if q["type"]!="fill_blank" else "Đáp án của bạn",14,INK,26,bold=True))
    count=fixed("0 ký tự",12,GRAY,80,26)
    row.add_widget(count)
    field.bind(text=lambda _,v:setattr(count,"text",f"{len(v)} ký tự"))
    c.add_widget(row)
    box=card(BEIGE,7)
    if hasattr(field,"background_normal"):
        field.background_normal=field.background_active=""
        field.background_color=rgb(BEIGE)
        field.padding=[dp(8),dp(7)]
    box.add_widget(field)
    controls=line(44)
    hint="Hán tự hoặc Pinyin" if q["type"]=="vi_to_zh" else "Không phân biệt hoa thường"
    controls.add_widget(txt(hint,11,GRAY,43))
    clear=button("Xóa",lambda *_:setattr(field,"text","") if not a.quiz_locked else None)
    clear.size_hint_x=.35
    controls.add_widget(clear)
    box.add_widget(controls)
    c.add_widget(box)
    if not exam and q["type"] in ("zh_to_vi","vi_to_zh"):
        key=a.word_index.questions.get(q["id"])
        if not key:return
        word=a.word_index.words[key][1]
        if q["type"]=="zh_to_vi":
            c.add_widget(pinyin_text("Từ khóa  ·  "+word["hanzi"]+"  "+word["meaning"],14))
            return
        parts=next((x["tokens"] for x in word["exercises"] if x["type"]=="reorder" and x["answer"]==q["answer"]),[])
        parts=list(dict.fromkeys(x for x in parts if has_hanzi(x)))
        if parts:
            import random
            random.shuffle(parts)
            c.add_widget(label("Từ khóa gợi ý · Chạm để chèn nhanh",13))
            g=grid(2)
            for token in parts:
                b=button(token+"  "+to_pinyin(token),lambda _,v=token:setattr(field,"text",field.text+v) if not a.quiz_locked else None)
                b.font_size=sp(13)
                g.add_widget(b)
            c.add_widget(g)

def pinyin_ok(q,value):
    import unicodedata,re
    if q["type"]!="vi_to_zh" or has_hanzi(value):return False
    def norm(s):
        s=unicodedata.normalize("NFD",s.lower()).replace("u\u0308","v")
        return re.sub(r"[\s.,?!。！？'’\u0300-\u036f]","",s)
    return any(has_hanzi(s) and norm(value)==norm(to_pinyin(s)) for s in [q["answer"],*q.get("acceptedAnswers",[])])

def results(a,score,answered):
    from continuation import after_quiz
    body=a.page("Kết quả",a.quiz_back,f"Hoàn thành lượt luyện tập {len(a.quiz)} câu",catalog=True)
    c=card()
    c.add_widget(txt("ĐIỂM LƯỢT NÀY",12,GRAY,19,bold=True))
    row=line(54)
    row.add_widget(txt(f"{score} / 100",29,progress_color(score),54,bold=True))
    row.add_widget(Ring(score,progress_color(score)))
    c.add_widget(row)
    c.add_widget(label("Bạn làm tốt lắm!" if score>=80 else "Cần củng cố thêm một chút!",15))
    row=line(63)
    for v,title,shade,ink in [(a.quiz_score,"Đúng",MINT,GREEN),(len(a.quiz_wrong),"Sai",PINK,RED),(a.quiz_skipped,"Bỏ qua","#F4F4F6",GRAY)]:
        cell=panel(BoxLayout(orientation="vertical",padding=dp(5)),shade,12)
        cell.add_widget(txt(str(v),18,ink,29,"center",True))
        cell.add_widget(txt(title,12,ink,22,"center"))
        row.add_widget(cell)
    c.add_widget(row)
    if a.quiz_skipped:c.add_widget(label(f"Chỉ tính điểm {answered} câu đã trả lời. Câu bỏ qua không bị trừ điểm.",13))
    body.add_widget(c)
    row=line(50)
    row.add_widget(button("Luyện lại",lambda *_:a.retry_quiz()))
    row.add_widget(button("Tiếp tục  →",lambda *_:after_quiz(a),True))
    body.add_widget(row)
    if not a.quiz_wrong:return
    section(body,"CÂU CẦN ÔN",RED,f"{len(a.quiz_wrong)} câu")
    for q in a.quiz_wrong:
        c=card()
        c.add_widget(label(f'Câu {a.quiz.index(q)+1} · '+q.get("instruction",q["question"] if q["type"]=="match_pairs" else "Ôn lại"),13,bold=True))
        if q["type"]=="match_pairs":
            g=grid(2)
            for h,v in q["pairs"]:
                box=card(BEIGE,8)
                box.add_widget(pinyin_text(h,17))
                box.add_widget(label("→ "+v,13))
                g.add_widget(box)
            c.add_widget(g)
        else:
            c.add_widget(pinyin_text(q["question"].replace("____"," [ ? ] "),18))
            box=card(MINT,10)
            box.add_widget(txt("ĐÁP ÁN ĐÚNG",11,GREEN,19,bold=True))
            w=pinyin_text(q["answer"],17)
            audio=q.get("audioText") or (q["answer"] if has_hanzi(q["answer"]) else "")
            box.add_widget(voiced(w,a.speaker(audio)) if audio else w)
            c.add_widget(box)
        body.add_widget(c)
    wrong=a.quiz_wrong[:]
    body.add_widget(button(f"Ôn lại {len(wrong)} câu sai này ngay",lambda *_:a.start_quiz(wrong,{"mistakes":True},a.quiz_back)))

def microphone(action):
    from kivy.graphics import Color,Line,Ellipse
    w=Tap(size_hint=(None,None),size=(dp(67),dp(67)),pos_hint={"center_x":.5})
    def draw(*_):
        w.canvas.clear()
        x,y=w.center
        with w.canvas:
            Color(*rgb(RED))
            Ellipse(pos=w.pos,size=w.size)
            Color(1,1,1,1)
            Line(rounded_rectangle=(x-dp(5),y-dp(5),dp(10),dp(20),dp(5)),width=dp(1.2))
            Line(circle=(x,y,dp(10),90,270),width=dp(1.2))
            Line(points=[x,y-dp(10),x,y-dp(16)],width=dp(1.2))
    w.bind(pos=draw,size=draw,on_release=lambda *_:action())
    draw()
    return w

def formula(c,l):
    parts=[x.strip() for x in l["formula"].split("+")]
    if len(parts)!=3 or max(map(len,parts))>10 or parts[1]!=l["hantu"]:
        c.add_widget(pinyin_text(l["formula"],18))
        return
    row=line(60)
    for i,text in enumerate(parts):
        if i:row.add_widget(fixed("+",14,RED,11,45))
        if i==1:
            block=panel(BoxLayout(orientation="vertical",padding=dp(3)),RED,13)
            block.size_hint_x=.68
            from display_controls import Reading
            reading=Reading(l.get("pinyin") or to_pinyin(text),12)
            reading.halign="center"
            reading.color=rgb(WHITE)
            block.add_widget(reading)
            block.add_widget(txt(text,17,WHITE,27,"center",True))
        else:
            block=panel(BoxLayout(padding=dp(3)),WHITE,11)
            title=txt(text,13,INK,52,"center",True)
            title.shorten=False
            block.add_widget(title)
        row.add_widget(block)
    c.add_widget(row)
