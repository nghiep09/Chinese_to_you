"""Forward navigation from completed practice and flashcard sessions."""
import sessions

from checkpoints import Track, vocab_track


def after_words(app, keys, flash=False):
    if not keys:
        return app.open_dashboard_practice()
    lesson = app.word_index.words[keys[-1]][0]
    group = app.word_index.by_lesson[lesson["id"]]
    track = vocab_track(app, lesson)
    i = track.index(lesson)
    back = lambda: app.app_vocab_lesson(lesson["id"])
    if len(keys) == 1 and keys[0] != group[-1] and track.allowed(i):
        nxt = group[group.index(keys[0])+1]
        if flash:
            return app.start_flashcards([nxt], back)
        return app.start_quiz(app.word_questions([nxt]), None, back)
    if set(keys).issubset(group) and track.allowed(i):
        if flash and len(keys)>1:
            return app.start_quiz(app.word_questions(group),
                                  {"id":lesson["id"],"score_group":"app_vocab_best"},back)
        return track.advance(i)
    if flash:
        return app.start_quiz(app.word_questions(keys),None,app.show_word_review)
    return app.open_dashboard_practice()


def after_quiz(app):
    lesson = app.quiz_lesson
    if lesson and lesson.get("mistakes"):
        from extra_study import mistakes
        return mistakes(app)
    if lesson and lesson.get("remedial"):
        track,i=lesson["remedial"]
        return track.advance(i)
    if lesson:
        if lesson.get("score_group") == "app_vocab_best":
            entry = next(x for x in app.vocab_lessons if x["id"] == lesson["id"])
            track = vocab_track(app,entry)
            return track.advance(track.index(entry))
        for level in app.grammar["levels"]:
            for i, item in enumerate(level["lessons"]):
                if item["id"] == lesson["id"]:
                    track = Track(app,"grammar",level["name"])
                    if app.quiz_wrong and not track.cleared() and track.practice_score(i)<80:
                        # Corrective practice cannot replace the full lesson score.
                        return app.start_quiz(app.quiz_wrong[:], {"remedial": (track,i)}, app.quiz_back)
                    return track.advance(i)
    keys = list(dict.fromkeys(app.word_index.questions.get(q["id"]) for q in app.quiz if q["type"]!="match_pairs"))
    if keys and None not in keys:
        return after_words(app,keys)
    if app.quiz_wrong:
        return app.start_quiz(app.quiz_wrong[:],None,app.quiz_back)
    return app.open_dashboard_practice()
