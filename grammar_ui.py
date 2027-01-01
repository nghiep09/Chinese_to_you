"""Native Kivy screens for grammar and dashboard; existing vocabulary stays intact."""
import sessions


from checkpoints import Track, vocab_track, vocab_completion
from functools import cached_property
from datetime import datetime, timezone
from pathlib import Path
import json, random, hashlib
import feedback
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from answer_field import answer_field
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform
from vocab_exercises import word_exercises
from vocab_repository import VocabRepository
from practice_engine import speech_match, chinese_only, SPEECH_PASS_SCORE
from vocab_navigation import group_lessons, level_key, select_word_questions, COMPANY_LEVEL
from grammar import load, write_json, correct, review_answer

from speaking_listening import SpeakingListeningUI
from conversations import ConversationUI
from vocab_study_ui import VocabularyStudyUI
from vocab_study import daily_stats
from study_plus_ui import StudyPlusUI
from progress_rows import result, aggregate, word_result

from display_controls import playback, voiced


class GrammarUI(ConversationUI, StudyPlusUI, VocabularyStudyUI, SpeakingListeningUI):
    def init_grammar(self):
        from main import ROOT

        self.vocab_repository = VocabRepository(ROOT / "assets")
        self.vocab_lessons = list(self.vocab_repository.lessons)
        previous = self.data_dir / "app_vocab_lessons.json"
        if previous.exists():
            old_lessons = json.loads(previous.read_text(encoding="utf-8"))
            meanings = {w["translation"] for lesson in self.vocab_lessons for w in lesson["words"]}
            for title, records in old_lessons.items():
                words = []
                for entry in records.values():
                    pieces, translation, accepted = entry["example"]
                    word = dict(
                        entry, tokens=pieces.split("|"), translation=translation, accepted=accepted
                    )
                    word["exercises"] = word_exercises(word, meanings, "excel:" + title)
                    words.append(word)
                self.vocab_lessons.append(dict(id="excel:" + title, title=title, words=words))
        self.grammar_path = self.data_dir / "grammar.json"
        self.progress_path = self.data_dir / "progress.json"
        try:
            self.study = json.loads(self.progress_path.read_text(encoding="utf-8"))
        except Exception:
            self.study = {}
        self.study.setdefault("best", {})
        self.study.setdefault("review", {})
        self.study.setdefault("vocab", {})
        self.study.setdefault("pronunciation_best", {})
        self.study.setdefault("listening_best", {})
        self.screen = "home"
        self.init_word_study()

    @cached_property
    def grammar(self):
        # Most sessions start in vocabulary. Only decode grammar on first use.
        from main import ROOT

        if self.grammar_path.is_file():
            try:
                return load(self.grammar_path)
            except Exception:
                import logging

                logging.exception("Cannot load local grammar; using bundled lessons")
        return load(ROOT / "assets/grammar.json")

    def persist_study(self):
        try:
            write_json(self.progress_path, self.study)
        except OSError as e:
            self.message("Không lưu được tiến độ", str(e))

    def vocab_key(self, e):
        return hashlib.sha256((e.hanzi + "\0" + e.meaning).encode()).hexdigest()

    def record_vocab(self, e, ok):
        if ok:
            self.study["vocab"][self.vocab_key(e)] = True  # finish() saves this together with the score

    def lessons(self):
        return [l for level in self.grammar["levels"] for l in level["lessons"]]

    def page(self, title, back, subtitle="", active="lessons", catalog=False):
        from main import button, label, vertical, rounded

        self.leave_plus_page()
        self.stop_recognition()
        self.page_back = back
        self.shell.clear_widgets()
        self.screen = "grammar"
        outer = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
        if catalog:
            from course_cards import header
            outer.padding=[dp(18),dp(10),dp(18),dp(4)]
            outer.spacing=dp(12)
            rounded(outer,"#F8F5F1",0)
            head=header(self,title,subtitle,back)
        else:
            rounded(outer, "#FCF8F5", 0)
            from display_controls import Gear
    
            head = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))
            b = button("‹", lambda *_: back())
            b.size_hint_x = None
            b.width = dp(48)
            head.add_widget(b)
            head.add_widget(label(title, 20))
            head.add_widget(Gear(self))
        self.shell.add_widget(outer)
        outer.add_widget(head)
        scroll = ScrollView(do_scroll_x=False)
        body = vertical()
        body.spacing = dp(13 if catalog else 10)
        scroll.add_widget(body)
        outer.add_widget(scroll)
        if subtitle and not catalog:
            body.add_widget(label(subtitle, 13))
        from home_redesign import navbar

        outer.add_widget(navbar(self, active))
        return body

    def show_home(self, *_):
        from home_redesign import dashboard

        self.leave_plus_page()
        dashboard(self)

    def open_dashboard_practice(self, *_):
        from practice77 import practice
        return practice(self)

    def show_profile(self, *_):
        from practice77 import profile
        return profile(self)

    def show_vocabulary(self, *_):
        from main import list_row
        from course_cards import vocabulary_card, vocabulary_tools

        body = self.page("Từ vựng", self.show_home, catalog=True)
        groups = group_lessons(self.vocab_lessons)
        hsk = [l for key, ls in groups.items() if key.startswith("HSK") for l in ls]
        for name, lessons, action, symbol in [
            ("Từ vựng HSK", hsk, self.app_vocab_levels, "汉"),
            ("Từ vựng công ty điện tử", groups.get(COMPANY_LEVEL, []), self.show_company_vocabulary, "电"),
        ]:
            score = vocab_completion(self,lessons)
            count = sum(len(l["words"]) for l in lessons)
            body.add_widget(vocabulary_card(name, action, symbol, count, len(lessons), score))
        vocabulary_tools(body, self)
        if groups.get("other"):
            body.add_widget(
                list_row("Bài học khác (đã nhập)", lambda *_: self.app_vocab_topics("other"))
            )

    def app_vocab_levels(self):
        groups={key:ls for key,ls in group_lessons(self.vocab_lessons).items() if key.startswith("HSK")}
        self.vocab_catalog(groups, "Từ vựng HSK", True)

    def show_company_vocabulary(self):
        groups={}
        for lesson in self.vocab_lessons:
            if level_key(lesson)==COMPANY_LEVEL:
                groups.setdefault(lesson["group_id"],[]).append(lesson)
        self.vocab_catalog(groups, "Từ vựng công ty điện tử", False)

    def vocab_catalog(self,groups,title,hsk):
        from course_cards import overview,level_card
        subtitle=f"Lộ trình {len(groups)} cấp độ" if hsk else f"{len(groups)} nhóm chủ đề"
        body=self.page(title,self.show_vocabulary,subtitle,catalog=True)
        all_lessons=[l for group in groups.values() for l in group]
        def stats(items):
            return sum(len(l["words"]) for l in items),vocab_completion(self,items)
        count,total=stats(all_lessons)
        overview(body,"Tỷ lệ bài đã đạt",f"{len(all_lessons)} bài • {count:,} từ",total)
        open_group=self.app_vocab_topics if hsk else self.company_topics
        for i,(key,items) in enumerate(groups.items()):
            count,percent=stats(items)
            locked = not vocab_track(self,items[0]).allowed()
            body.add_widget(level_card(key if hsk else items[0]["group_title"],lambda _,k=key:open_group(k),f"{len(items)} bài","Đang khóa" if locked else f"{count:,} từ",percent,i))

    def company_topics(self, group):
        lessons = [
            l for l in self.vocab_lessons if level_key(l) == COMPANY_LEVEL and l.get("group_id") == group
        ]
        if not lessons:
            return self.show_company_vocabulary()
        self.render_vocab_topics(lessons, lessons[0]["group_title"], self.show_company_vocabulary)

    def app_vocab_topics(self, level):
        if level == COMPANY_LEVEL:
            return self.show_company_vocabulary()
        lessons = group_lessons(self.vocab_lessons).get(level, [])
        self.render_vocab_topics(
            lessons,
            "Bài học khác" if level == "other" else level,
            self.show_vocabulary if level == "other" else self.app_vocab_levels,
        )

    def render_vocab_topics(self, lessons, title, back):
        from main import list_row

        if not lessons:
            return back()
        track = vocab_track(self,lessons[0])
        if track.kind == "vocab":
            from course_cards import hsk_topics
            return hsk_topics(self, track, back)
        body = self.page(title, back, f"{len(lessons)} bài · Đạt 16/20 để mở bài",catalog=True)
        track.add(body)
        for lesson in lessons:
            key = lesson["id"]
            score, done = result(self.study, "app_vocab_best", key)
            preview = "，".join(w["hanzi"] for w in lesson["words"][:5])
            body.add_widget(
                list_row(
                    lesson["title"], lambda _, k=key: self.app_vocab_lesson(k), track.status(track.index(lesson))+" · "+preview, score, done
                )
            )


    def vocab_lesson_back(self, lesson):
        if level_key(lesson) == COMPANY_LEVEL:
            return self.company_topics(lesson["group_id"])
        return self.app_vocab_topics(level_key(lesson))

    def app_vocab_lesson(self, key):
        from main import button, list_row, vertical

        lesson = next(l for l in self.vocab_lessons if l["id"] == key)
        track = vocab_track(self,lesson)
        if not track.guard(track.index(lesson)):
            return
        self.course_pages = getattr(self,"course_pages",{})
        self.course_pages[track.prefix]=track.index(lesson)//20
        from word_cards import lesson_cards
        body = lesson_cards(self,lesson,track)
        body.add_widget(
            button(
                "Bắt đầu luyện tập",
                lambda *_: self.start_quiz(
                    [q for w in lesson["words"] for q in select_word_questions(w)],
                    {"id": key, "score_group": "app_vocab_best"},
                    lambda: self.app_vocab_lesson(key),
                ),
                True,
            )
        )
        track.add(body,track.index(lesson))
        body.add_widget(
            list_row(
                "Flashcard bài này",
                lambda *_: self.start_flashcards(
                    self.word_index.by_lesson[key], lambda: self.app_vocab_lesson(key)
                ),
            )
        )


    def show_personal_vocabulary(self, *_):
        self.stop_recognition()
        self.leave_plus_page()
        self.shell.clear_widgets()
        self.shell.add_widget(self.vocab_root)
        self.screen = "vocab"

    def show_levels(self,*_):
        from course_cards import overview,level_card
        levels=self.grammar["levels"]
        body=self.page("Ngữ pháp",self.show_home,f"Lộ trình {len(levels)} cấp độ",catalog=True)
        lessons=self.lessons()
        total=aggregate(self.study,"best",[l["id"] for l in lessons])[0]
        overview(body,"Tổng tiến độ ngữ pháp",f"{len(lessons)} bài • {sum(len(l['exercises']) for l in lessons):,} câu",total,"文")
        for level in levels:
            items=level["lessons"]
            percent=aggregate(self.study,"best",[l["id"] for l in items])[0]
            body.add_widget(level_card(level["name"],lambda _,lv=level:self.show_level(lv),f"{len(items)} bài","Đang khóa" if items and not Track(self,"grammar",level["name"]).allowed() else f"{sum(len(l['exercises']) for l in items):,} câu",percent))

    def show_level(self, level):
        from main import label, list_row

        track = Track(self,"grammar",level["name"]) if level["lessons"] else None
        if track:
            from course_cards import course_list
            return course_list(track,self.show_levels)
        body = self.page(level["name"], self.show_levels,catalog=True)
        if not level["lessons"]:
            body.add_widget(label("Chưa có bài học ở cấp độ này."))

    def speaker(self, text):
        from scene_study import audio

        return audio(self, text)

    def speak_grammar(self, text):
        if platform == "android":
            self.play_answer(text)
        else:
            self.message(
                "Phát âm", "Chức năng dùng bộ giọng tiếng Trung của Android. Hãy thử trên điện thoại."
            )

    def launch_lesson_video(self, url):
        from youtube_webview import open_in_app

        if not open_in_app(url):
            self.message(
                "Không mở được video",
                "Không thể mở WebView trên thiết bị này. Hãy cập nhật Android System WebView và kiểm tra liên kết video.",
            )

    def show_lesson(self, l, level):
        from main import button, label, card, pinyin_text

        track = Track(self,"grammar",level["name"])
        if not track.guard(track.index(l)):
            return
        self.course_pages = getattr(self,"course_pages",{})
        self.course_pages[track.prefix]=track.index(l)//20
        body = self.page(l["title"], lambda: self.show_level(level), level["name"],catalog=True)
        from practice77 import section,BLUE,RED,txt
        c = card()
        c.add_widget(
            voiced(pinyin_text(l["hantu"], 46, known=l.get("pinyin")), self.speaker(l["hantu"]))
        )
        c.add_widget(label(l["meaning"], 17,bold=True))
        body.add_widget(c)
        c = card()
        section(c,"Cách sử dụng")
        c.add_widget(pinyin_text(l["description"], 16))
        body.add_widget(c)
        c = card("#FFF0F1")
        c.add_widget(txt("CÔNG THỨC",13,RED,22,bold=True))
        from practice77 import formula
        formula(c,l)
        body.add_widget(c)
        if l.get("notes"):
            body.add_widget(pinyin_text("Lưu ý: " + l["notes"], 14))
        if l.get("video_url"):
            from youtube_links import youtube_url

            url = youtube_url(l["video_url"])
            if url:
                c = card("#FFF0F1")
                c.add_widget(label("Video hướng dẫn trên YouTube", 18))
                c.add_widget(label("Xem video ngay trong ứng dụng, không cần chuyển sang YouTube.", 13))
                c.add_widget(
                    button(
                        "▶ Xem video trong ứng dụng", lambda *_, u=url: self.launch_lesson_video(u), True
                    )
                )
                body.add_widget(c)
        for e in l.get("examples", []):
            c = card()
            section(c,"Ví dụ",BLUE)
            c.add_widget(
                voiced(pinyin_text(e["hantu"], 25, known=e.get("pinyin")), self.speaker(e["hantu"]))
            )
            c.add_widget(label(e["meaning"], 15))
            body.add_widget(c)
        body.add_widget(
            button(
                "Bắt đầu luyện tập  →",
                lambda *_: self.start_quiz(l["exercises"], l, lambda: self.show_lesson(l, level)),
                True,
            )
        )



    def start_quiz(self, questions, lesson, back):
        self.quiz = list(questions)
        if not self.quiz:
            self.message("Chưa có câu hỏi", "Bài này chưa có câu hỏi.")
            return
        if not (lesson or {}).get("mistakes") and not (lesson or {}).get("checkpoint") and all(q["id"] in self.word_index.questions for q in self.quiz):
            from exam_plan import matching
            keys=list(dict.fromkeys(self.word_index.questions[q["id"]] for q in self.quiz))
            source,focus=self.word_index.words[keys[0]]
            pool=source["words"] if len(keys)<6 else [self.word_index.words[k][1] for k in keys]
            pair=matching(pool,focus)
            if pair:
                self.quiz.append(pair)
        self.track_quiz_start(self.quiz)
        self.quiz_lesson = lesson
        self.quiz_back = back
        self.answer_history={}
        self.quiz_index = 0
        self.quiz_score = 0
        self.quiz_wrong = []
        self.quiz_skipped = 0
        self.render_quiz()

    def render_quiz(self):
        from main import button, label, card, pinyin_text, vertical, ProgressTrack

        q = self.quiz[self.quiz_index]
        self.current_draft=getattr(self,"_restore_draft",{})
        self._restore_draft={}
        draft=self.current_draft
        exam = bool((self.quiz_lesson or {}).get("checkpoint"))
        title="Kiểm tra" if exam else "Luyện tập"
        if q.get("fresh"):
            title="Vận dụng"
        if q["type"]=="match_pairs":
            title="Nối từ"
        import practice77 as ui
        sub=q.get("instruction") or {"match_pairs":"Ghép từ tiếng Trung với nghĩa tiếng Việt","speak_repeat":"Đọc lại câu tiếng Trung"}.get(q["type"],"Chọn đáp án đúng")
        body=self.page(title+"|"+f"Câu {self.quiz_index+1}/{len(self.quiz)}",self.quiz_back,sub,catalog=True)
        self.quiz_locked = False
        self.quiz_answer = ""
        self.quiz_selected = []
        self.quiz_check=None
        import inline78
        self.quiz_body=body
        inline78.navigation(body,self.quiz_index,self.answer_history)
        ui.segments(body,self.quiz_index,len(self.quiz))
        c = card(padding=9 if q["type"]=="match_pairs" else 14)
        body.add_widget(c)
        if q["type"]=="match_pairs":
            from pair_ui import show_pairs
            self.quiz_input=None
            self.quiz_buttons=[]
            return show_pairs(self,c,q)
        names = {
            "multiple_choice": "Trắc nghiệm",
            "fill_blank": "Điền từ",
            "reorder": "Sắp xếp câu",
            "zh_to_vi": "Dịch Trung → Việt",
            "vi_to_zh": "Dịch Việt → Trung",
            "speak_repeat": "Luyện nói · Đọc lại câu",
        }
        ui.prompt(self,c,q,q.get("instruction") or names[q["type"]],exam)
        self.quiz_input = None
        self.quiz_buttons = []
        if q["type"] == "speak_repeat":
            self.quiz_listen = playback("Nghe phát âm mẫu", lambda *_: self.listen_quiz_sentence(q))
            c.add_widget(self.quiz_listen)
            mic=card("#FFF6F6")
            self.quiz_mic = ui.microphone(self.begin_quiz_speech)
            mic.add_widget(self.quiz_mic)
            mic.add_widget(ui.txt("Bấm micro để đọc lại câu",16,ui.INK,27,"center",True))
            self.quiz_speech_status = label("Đọc to câu trên, sau đó kiểm tra kết quả nhận dạng.",14)
            mic.add_widget(self.quiz_speech_status)
            c.add_widget(mic)
            c.add_widget(label("Đạt khi mức khớp chữ Hán từ 80/100. Không chấm thanh điệu.",13))
            self.quiz_skip = button("Bỏ qua câu này (không tính điểm)",lambda *_:self.skip_quiz_speech())
        elif q["type"] == "multiple_choice":
            opts = q["options"][:]
            random.shuffle(opts)
            opts=draft.setdefault("order",opts)
            for n,opt in enumerate(opts):
                b = button(chr(65+n)+"    "+opt, lambda w, o=opt: self.choose_option(o))
                b.halign="left"
                b.padding=[dp(8),dp(2)]
                b.background_color=ui.rgb("#F7F7F6")
                self.quiz_buttons.append((b, opt))
                c.add_widget(b)
        elif q["type"] == "reorder":
            self.quiz_tokens = q["tokens"][:]
            random.shuffle(self.quiz_tokens)
            self.quiz_tokens=draft.setdefault("order",self.quiz_tokens)
            self.quiz_selected=list(draft.get("selected",[]))
            self.quiz_selected_box = vertical()
            self.quiz_bank = GridLayout(cols=3, spacing=dp(6), size_hint_y=None)
            self.quiz_bank.bind(minimum_height=self.quiz_bank.setter("height"))
            c.add_widget(label("Đáp án của bạn", 13))
            c.add_widget(self.quiz_selected_box)
            c.add_widget(ui.txt(f"KHO TỪ   ·   {len(self.quiz_tokens)} từ",13,ui.GRAY,24,bold=True))
            c.add_widget(self.quiz_bank)
            self.render_quiz_tokens()
        else:
            self.quiz_input = answer_field(
                font_name="StudyFont",
                font_size=sp(20),
                size_hint_y=None,
                height=dp(55 if q["type"]=="fill_blank" else 94),
                hint_text={"zh_to_vi":"Nhập bản dịch tiếng Việt…","vi_to_zh":"Nhập Hán tự hoặc Pinyin…"}.get(q["type"],"Nhập đáp án…"),
                multiline=True,
            )
            ui.entry(self,c,q,exam)
        self.quiz_check = button("Kiểm tra đáp án", lambda *_: self.submit_quiz(), True)
        if q.get("fresh"):self.quiz_check.text="Nộp bài" if self.quiz_index+1==len(self.quiz) else "Câu tiếp theo"
        c.add_widget(self.quiz_check)
        self.quiz_check.background_disabled_normal=self.quiz_check.background_normal
        self.quiz_check.disabled_color=ui.rgb("#686863")
        self.quiz_check.bind(disabled=lambda w,v:setattr(w,"background_color",ui.rgb("#EAE8E2" if v else ui.RED)))
        self.quiz_check.disabled=True
        if q["type"]=="reorder":self.quiz_check.disabled=len(self.quiz_tokens)!=len(self.quiz_selected)
        if self.quiz_input is not None:
            self.quiz_input.bind(text=lambda w,v:setattr(self.quiz_check,"disabled",not v.strip()) if self.quiz_input is w and not self.quiz_locked else None)
        if q["type"]=="speak_repeat":
            self.quiz_check.text="Kiểm tra kết quả nhận dạng"
            c.add_widget(self.quiz_skip)
        if q["type"] == "speak_repeat":
            self.quiz_check.disabled = True
            if draft.get("heard"):self.accept_quiz_speech(draft["heard"])
        if self.quiz_input is not None:
            self.quiz_input.text=draft.get("text","")
            self.quiz_check.disabled=not self.quiz_input.text.strip()
            self.quiz_input.bind(text=lambda w,v:sessions.draft(self,text=v) if self.quiz_input is w else None)
        if draft.get("choice"):self.choose_option(draft["choice"])
        sessions.quiz(self)

    def listen_quiz_sentence(self, q):
        was_listening = getattr(self, "_speak_event", None) is not None
        self.stop_recognition()
        if was_listening:
            self.quiz_speech_status.text = "Đã dừng micro. Nghe mẫu rồi bấm micro để đọc lại."
        self.speak_grammar(q["audioText"])

    def begin_quiz_speech(self):
        if self.quiz_locked:
            return
        self.quiz_answer = ""
        self.quiz_check.disabled = True
        if platform != "android":
            self.quiz_speech_status.text = (
                "Nhận dạng giọng nói cần Android. Có thể bỏ qua mà không tính sai."
            )
            return
        self.begin_speech(self.accept_quiz_speech, self.quiz_speech_status)

    def accept_quiz_speech(self, heard):
        if self.quiz_locked or self.quiz[self.quiz_index]["type"] != "speak_repeat":
            return
        if not chinese_only(heard):
            self.quiz_speech_status.text = "Chưa nhận dạng được chữ Hán. Hãy đọc lại câu."
            return
        self.quiz_answer = heard
        sessions.draft(self,heard=heard)
        self.quiz_speech_status.text = (
            "Nhận dạng: " + heard + "\nBạn có thể thử lại hoặc kiểm tra đáp án."
        )
        self.quiz_check.disabled = False

    def skip_quiz_speech(self):
        if self.quiz_locked or self.quiz[self.quiz_index]["type"] != "speak_repeat":
            return
        self.stop_recognition()
        self.track_quiz_skip(self.quiz[self.quiz_index])
        q=self.quiz[self.quiz_index]
        self.answer_history[self.quiz_index]=(q["question"],"",q["answer"],None)
        self.quiz_skipped += 1
        self.quiz_locked = True
        self.advance_quiz()

    def choose_option(self, opt):
        if self.quiz_locked:
            return
        self.quiz_answer = opt
        self.quiz_check.disabled=False
        feedback.select(self.quiz_buttons, opt)
        sessions.draft(self,choice=opt)

    def render_quiz_tokens(self):
        from main import button, pinyin_text

        sessions.draft(self,selected=list(self.quiz_selected))
        self.quiz_selected_box.clear_widgets()
        self.quiz_bank.clear_widgets()
        from practice77 import grid,txt,BEIGE,card
        tray=card(BEIGE,8)
        if self.quiz_selected:
            picks=grid(3)
            for idx in self.quiz_selected:
                picks.add_widget(button(self.quiz_tokens[idx],lambda _,n=idx:self.toggle_quiz_token(n)))
            tray.add_widget(picks)
        else:
            tray.add_widget(txt("Chạm vào từ bên dưới để ghép câu",13,"#777777",55,"center"))
        self.quiz_selected_box.add_widget(tray)
        if self.quiz_check:self.quiz_check.disabled=len(self.quiz_tokens)!=len(self.quiz_selected)
        for i, t in enumerate(self.quiz_tokens):
            b = button(t, lambda _, n=i: self.toggle_quiz_token(n))
            b.disabled = i in self.quiz_selected
            self.quiz_bank.add_widget(b)
        feedback.tokens(self.quiz_bank.children[::-1], self.quiz_selected)
        self.quiz_selected_box.add_widget(button("Xóa lựa chọn", lambda *_: self.reset_quiz_tokens()))

    def toggle_quiz_token(self, i):
        if not self.quiz_locked:
            if i in self.quiz_selected:self.quiz_selected.remove(i)
            else:self.quiz_selected.append(i)
            self.render_quiz_tokens()

    def reset_quiz_tokens(self):
        if not self.quiz_locked:
            self.quiz_selected = []
            self.render_quiz_tokens()

    def submit_quiz(self):
        from main import label, card, pinyin_text

        if self.quiz_locked:
            return
        q = self.quiz[self.quiz_index]
        a = (
            self.quiz_input.text
            if self.quiz_input
            else (
                "".join(self.quiz_tokens[i] for i in self.quiz_selected)
                if q["type"] == "reorder"
                else self.quiz_answer
            )
        )
        if not a.strip() or (
            q["type"] == "reorder" and len(self.quiz_selected) != len(self.quiz_tokens)
        ):
            self.message("Chưa hoàn thành", "Hãy nhập hoặc chọn đủ đáp án.")
            return
        self.quiz_locked = True
        self.quiz_check.disabled = True
        if self.quiz_input:
            if hasattr(self.quiz_input, "focus"):
                self.quiz_input.focus = False
            self.quiz_input.disabled = True
        speaking = q["type"] == "speak_repeat"
        if speaking:
            self.stop_recognition()
            self.quiz_mic.disabled = True
            self.quiz_skip.disabled = True
            match = max(
                speech_match(expected, a) for expected in [q["answer"], *q.get("acceptedAnswers", [])]
            )
            ok = match >= SPEECH_PASS_SCORE
        else:
            from practice77 import pinyin_ok
            ok = correct(q, a) or pinyin_ok(q,a)
        if not q.get("fresh"):
            self.answer_history[self.quiz_index]=(q["question"],a,q["answer"],ok)
        self.quiz_score += int(ok)
        if not ok:
            self.quiz_wrong.append(q)
        is_word = self.track_quiz_answer(q, ok) or q["type"]=="match_pairs" or q.get("format")=="word_meaning"
        wk = self.word_index.questions.get(q["id"])
        company = bool(wk and level_key(self.word_index.words[wk][0]) == COMPANY_LEVEL)
        if q.get("fresh"):
            self.answer_history[self.quiz_index]=(q["question"],a,None,None)
            q["given"]=a
        else:
            self.log_skill(
                "speaking" if speaking else "company" if company else "vocab" if is_word else "grammar", ok
            )
        from extra_study import record_extra
        marks=list(self.pair_marks) if q["type"]=="match_pairs" else []
        record_extra(self,q,ok)
        if not is_word and not q.get("fresh"):
            review_answer(self.study, q, a, ok)
        sessions.quiz(self,True)
        if marks:return self.reveal_pairs(marks)
        if q.get("fresh"):
            self.advance_quiz()
            return
        import inline78
        inline78.show(self,q,ok,a,match if speaking else None)

    def advance_quiz(self):
        if not self.quiz_locked:
            return
        self.quiz_index += 1
        if self.quiz_index < len(self.quiz):
            self.render_quiz()
            return
        self.show_results()

    def show_results(self):
        from main import button, label, card, pinyin_text

        answered = len(self.quiz) - self.quiz_skipped
        score = round(100 * self.quiz_score / answered) if answered else 0
        l = self.quiz_lesson
        sessions.clear(self,sessions.quiz_slot(self))
        if l and l.get("mistakes"):
            l=None
        if l and l.get("checkpoint"):
            track,i=l["checkpoint"]
            return track.finish(i,self.quiz_score,len(self.quiz))
        if l and not l.get("remedial") and not self.quiz_skipped:
            scores = self.study.setdefault(l.get("score_group", "best"), {})
            scores[l["id"]] = max(score, scores.get(l["id"], 0))
            self.persist_study()
        from practice77 import results
        results(self,score,answered)

    def retry_quiz(self):
        keys = [self.word_index.questions.get(q["id"]) for q in self.quiz if q["type"]!="match_pairs"]
        questions = self.word_questions(list(dict.fromkeys(keys))) if keys and all(keys) else self.quiz
        self.start_quiz(questions, self.quiz_lesson, self.quiz_back)

    def due_questions(self):
        now = datetime.now(timezone.utc)
        return [
            r["question"]
            for r in sorted(self.study["review"].values(), key=lambda r: (-r["wrong"], r["due"]))
            if datetime.fromisoformat(r["due"]) <= now
        ]

    def review_pronunciation(self, mode, due_only=False):
        records = self.study["review"]
        prefix = "SPEAK-" + mode + "-"
        ids = {
            k[len(prefix) :]
            for k, r in records.items()
            if k.startswith(prefix)
            and (not due_only or datetime.fromisoformat(r["due"]) <= datetime.now(timezone.utc))
        }
        if ids:
            self.start_speaking(mode, ids)
        else:
            self.message("Chưa có câu ôn", "Không tìm thấy câu cần ôn cho chế độ này.")

    def review_listening(self, typ, due_only=False):
        records = self.study["review"]
        prefix = "LIST-" + typ + "-"
        ids = {
            k[len(prefix) :]
            for k, r in records.items()
            if k.startswith(prefix)
            and (not due_only or datetime.fromisoformat(r["due"]) <= datetime.now(timezone.utc))
        }
        if ids:
            self.start_listening(typ, ids)
        else:
            self.message("Chưa có câu ôn", "Không tìm thấy câu cần ôn cho dạng bài này.")

    def show_review(self, *_):
        from main import button, label, card, pinyin_text

        body = self.page("Ôn tập thông minh", self.show_home)
        from extra_study import mistakes,frequent
        body.add_widget(button(f"Từ hay sai · {len(frequent(self))} từ",lambda *_:mistakes(self)))
        records = self.study["review"]
        due = self.due_questions()
        stats = daily_stats(self.study, self.word_index)
        body.add_widget(
            button(f"Ôn từ vựng · {stats['due']} từ đến hạn", lambda *_: self.show_word_review(), True)
        )
        records = {k: r for k, r in records.items() if k not in self.word_index.questions}
        due = [q for q in due if q["id"] not in self.word_index.questions]
        body.add_widget(label(f"{len(due)} câu đến hạn · {len(records)} câu đã lưu", 16))
        grammar_all = [
            r["question"]
            for r in records.values()
            if r["question"].get("type")
            in ("multiple_choice", "fill_blank", "reorder", "zh_to_vi", "vi_to_zh")
        ]
        grammar_due = [
            q
            for q in due
            if q.get("type") in ("multiple_choice", "fill_blank", "reorder", "zh_to_vi", "vi_to_zh")
        ]
        if grammar_due:
            body.add_widget(
                button(
                    "Ôn ngữ pháp đến hạn",
                    lambda *_: self.start_quiz(grammar_due, None, self.show_review),
                    True,
                )
            )
        if grammar_all:
            body.add_widget(
                button(
                    "Ôn toàn bộ ngữ pháp sai",
                    lambda *_: self.start_quiz(grammar_all, None, self.show_review),
                )
            )
        for mode, name in [("translate", "Nhìn Việt → Nói Trung"), ("repeat", "Nghe Trung → Nói lại")]:
            if any(k.startswith("SPEAK-" + mode + "-") for k in records):
                body.add_widget(
                    button("Ôn phát âm: " + name, lambda _, m=mode: self.review_pronunciation(m))
                )
        for typ, name in [
            ("choose", "Chọn nghĩa"),
            ("fill", "Điền chữ"),
            ("reorder", "Xếp câu"),
            ("comprehension", "Nghe hiểu"),
        ]:
            if any(k.startswith("LIST-" + typ + "-") for k in records):
                body.add_widget(button("Ôn nghe: " + name, lambda _, t=typ: self.review_listening(t)))
        for r in sorted(records.values(), key=lambda r: -r["wrong"]):
            c = card()
            c.add_widget(pinyin_text(r["question"]["question"], 18))
            c.add_widget(label(f"Sai {r['wrong']} lần · Đúng liên tiếp {r['streak']}"))
            c.add_widget(
                label(
                    "Ôn tiếp: " + datetime.fromisoformat(r["due"]).astimezone().strftime("%d/%m %H:%M"),
                    13,
                )
            )
            body.add_widget(c)

    def pick_lesson_file(self, title, filters, load_file):
        from main import button

        if platform == "android":
            from android_picker import DocumentPicker

            if self.picker is None:
                self.picker = DocumentPicker(
                    self.data_dir, self.choose_sheet, lambda msg: self.message("Lỗi chọn tệp", msg)
                )
            self.picker.selected = load_file
            self.picker.open()
            return
        c = BoxLayout(orientation="vertical")
        chooser = FileChooserListView(path=str(Path.home()), filters=filters)
        c.add_widget(chooser)

        def selected(*_):
            if chooser.selection:
                self.dismiss()
                load_file(chooser.selection[0])

        c.add_widget(button("Nhập", selected, True))
        c.add_widget(button("Hủy", lambda *_: self.dismiss()))
        self.show_popup(title, c)
