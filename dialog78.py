import re
from kivy.metrics import dp,sp
from kivy.utils import get_color_from_hex as rgb
from practice77 import txt,fixed,line,segments,RED,GRAY,BLUE,INK,PINK,MINT,WHITE
from main import button,card,label,vertical
from scene_study import marked,row,WordText,audio
from display_controls import Reading
from pinyin_lookup import to_pinyin

def topic(s,detail):
    bar=line(30)
    bar.add_widget(fixed(s.level,12,RED,58,25,PINK,10))
    name=re.split(r"Chủ đề \d+[:：]\s*|^HSK\s*\d(?:\s*\(.*?\))?\s*[-–]\s*",s.lesson["title"])[-1]
    title=label(name,14,bold=True)
    bar.add_widget(title)
    bar.bind(minimum_height=lambda w,v:setattr(w,'height',max(dp(30),v)))
    bar.add_widget(fixed(detail,12,BLUE,103,26,"#ECF4FF",10))
    s.body.add_widget(bar)

def caption(s,hidden):
    data=s.lines[s.index]
    turn=data["turn"]
    s.body.clear_widgets()
    s.tabs(0)
    topic(s,f"Lượt {s.index+1}/{len(s.lines)}")
    segments(s.body,s.index,len(s.lines))
    box=card()
    box.spacing=dp(6)
    person=turn["speaker"]
    top=line(49)
    top.add_widget(fixed(person[-1:],20,RED,42,42,PINK,12))
    name=vertical()
    name.spacing=0
    name.add_widget(txt(person,17,INK,24,bold=True))
    py=turn["pinyin"].split(":")[0] if ":" in turn["pinyin"] else to_pinyin(person)
    reading=Reading(py,12)
    reading.color=rgb(BLUE)
    name.add_widget(reading)
    top.add_widget(name)
    if not hidden and s.stage in ("listen","done"):
        def replay(*_):
            if s.event:s.pause()
            s.app.speak_grammar(data["text"])
        b=button("Nghe câu",replay)
        b.background_color=rgb("#EAF3FF")
        b.color=rgb(BLUE)
        b.size_hint_x=None
        b.width=dp(101)
        top.add_widget(b)
    box.add_widget(top)
    if hidden:box.add_widget(label("Đến lượt bạn nói",21))
    else:
        words={w["han"]:w for w in s.lesson["words"] if w["han"] in data["text"]}
        sentence,terms=marked(data["text"],words)
        sentence.bind(on_ref_press=lambda _,key:s.lookup(words[terms[int(key)]]))
        inside=card("#F8F8F6")
        help_on=getattr(s,"help_on",True) and s.stage in ("listen","done")
        if help_on:
            py=s.line_help("pinyin")
            if py.startswith("Cả lượt"):py=to_pinyin(data["text"])
            reading=Reading(py,16)
            reading.color=rgb(BLUE)
            inside.add_widget(reading)
        inside.add_widget(sentence)
        box.add_widget(inside)
        if help_on:
            box.add_widget(txt("NGHĨA TIẾNG VIỆT",12,GRAY,21,bold=True))
            box.add_widget(label(s.line_help("vi").removeprefix("Cả lượt · ") if data["count"]==1 else s.line_help("vi"),16))
    s.body.add_widget(box)
    s.status=label("",14)
    s.status.height=0
    s.body.add_widget(s.status)

def controls(s):
    s.action("Tiếp tục nghe  →",lambda:s.play(s.end,s.after))
    if s.stage=="listen":
        s.body.add_widget(row(button("Xem bài học",lambda *_:s.switch_tab(1)),button("Bỏ qua & Đọc lại",lambda *_:s.practice(None))))
        def toggle():
            s.help_on=not getattr(s,"help_on",True)
            s.play_controls()
        s.action("Ẩn / hiện phiên âm và nghĩa",toggle,False)
    else:s.action("Xem phiên âm và nghĩa",s.hint,False)

TAGS={"好久不见":"Cụm từ","搬家":"Động từ","合适":"Tính từ",**dict.fromkeys("房子 食堂 邮局 宿舍 房租 卫生间 中介公司".split(),"Danh từ")}

def vocabulary(s,items):
    a=s.app
    f=getattr(s,"word_filter",0)
    s.body.add_widget(txt("Danh sách từ vựng",18,INK,27,bold=True))
    s.body.add_widget(txt("Chạm ngôi sao để lưu ôn tập",13,GRAY,20))
    tabs=[]
    def select(n):
        s.word_filter=n
        s.reference(1)
    for n,title in enumerate([f"Tất cả ({len(items)})","Chưa nhớ","Đã đánh dấu"]):
        b=button(title,lambda _,v=n:select(v),n==f)
        b.font_size=sp(12)
        tabs.append(b)
    s.body.add_widget(row(*tabs))
    known={a.word_index.words[k][1]["hanzi"] for k,r in a.study.get("word_progress",{}).items() if r.get("rating",0)>=2 and k in a.word_index.words}
    seen=a.study.get("scene_known",{})
    shown=[]
    for i,w in enumerate(items):
        star=s.save_button(w)
        if f==2 and not star.saved:continue
        if f==1 and seen.get(w["han"]+"|"+w["vi"],w["han"] in known):continue
        shown.append(w)
        box=card(padding=9)
        info=vertical()
        info.spacing=0
        han=WordText(w["han"],lambda _,item=w:s.lookup(item))
        han.font_size=sp(19)
        py=Reading(w["py"],13)
        py.color=rgb(BLUE)
        if len(w["han"])<=4:
            han.size_hint_x=None
            han.width=dp(21*len(w["han"])+5)
            py.pos_hint={"center_y":.5}
            info.add_widget(row(han,py))
        else:
            info.add_widget(han)
            info.add_widget(py)
        meaning=label(w["vi"],14)
        tag=w.get("pos") or TAGS.get(w["han"])
        info.add_widget(row(meaning,fixed(tag,10,"#08785F",57,20,MINT,7)) if tag else meaning)
        sound=audio(s,w["han"])
        sound.blue=True
        box.add_widget(row(fixed(str(i+1),12,GRAY,22,26,"#F4F4F4"),info,star,sound))
        s.body.add_widget(box)
    if shown:s.action("Luyện tập từ vựng",lambda:s.review(1,shown))
    else:s.body.add_widget(label("Chưa có từ nào trong mục này.",15))
