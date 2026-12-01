"""Grounding, language parity, and distinct branches for both guided modes."""

import itertools
import unittest

from reflection import OPTIONS, default_answers, follow_up, label, reflection, summary


def quick(**fields):
    return dict({"feeling": "overwhelmed", "source": "task", "intensity": 4,
                 "need": "one small step", "signal": "thoughts get loud", "detail": ""}, **fields)


def deep(**fields):
    return dict({"state": "rumination", "scene": "alone", "signal": "thoughts get loud",
                 "support": "explain the mechanism", "intensity": 2, "detail": ""}, **fields)


class ReflectionTests(unittest.TestCase):
    def test_fields_appear_in_both_languages(self):
        for mode, a, fields in (
            ("light", quick(detail="Only the outline is due today."), ("feeling", "source", "need", "signal")),
            ("deep", deep(feeling="hurt", detail="An old message came to mind."), ("state", "scene", "signal", "support", "feeling")),
        ):
            for lang in ("en", "zh"):
                sections = reflection(mode, a, lang)
                self.assertEqual(len(sections), 5)
                text = " ".join(body for _, body in sections)
                for field in fields:
                    self.assertIn(label(field, a[field], lang), text)
                self.assertNotIn(a["detail"], text)  # Explain and act, rather than repeat the note.
                self.assertIn(f"{a['intensity']}/5", text)

    def test_selected_signals_and_settings_change_explanation_and_action(self):
        for lang in ("en", "zh"):
            explanations = set()
            for signal in OPTIONS["signal"]:
                text = reflection("deep", deep(signal=signal), lang)[1][1]
                explanations.add(text.replace(label("signal", signal, lang), ""))
            self.assertEqual(len(explanations), len(OPTIONS["signal"]))
            actions = {reflection("deep", deep(scene=scene), lang)[3][1] for scene in OPTIONS["scene"]}
            self.assertEqual(len(actions), len(OPTIONS["scene"]))
            note = "x" * 850 + " END"
            self.assertNotIn(note, reflection("deep", deep(detail=note), lang)[1][1])
            self.assertNotEqual(reflection("light", quick(intensity=5), lang)[2],
                                reflection("light", quick(intensity=2), lang)[2])

    def test_variation_is_in_the_actual_actions(self):
        values = ("task", "body", "relationship", "future", "judgment", "loneliness", "past", "other")
        actions = [reflection("light", quick(source=source), "en")[3][1] for source in values]
        self.assertEqual(len(set(actions)), len(values))
        self.assertIn("under five minutes", actions[0])
        self.assertIn("stop", actions[0])

    def test_alone_does_not_invent_context_or_loneliness(self):
        a = deep()
        for lang, prohibited in (("en", ("judg", "before starting", "lonely", "loneliness")),
                                  ("zh", ("被评价", "开始之前", "孤独"))):
            text = " ".join(body for _, body in reflection("deep", a, lang))
            text += " ".join(follow_up("deep", a, lang, k) for k in ("understand", "action", "express", "trigger"))
            for term in prohibited:
                self.assertNotIn(term, text.lower())
        self.assertNotEqual(reflection("deep", deep(state="relationship sensitivity", scene="in groups"), "en")[3],
                            reflection("deep", a, "en")[3])

    def test_explicit_notes_inform_unspecified_sources_without_inventing_context(self):
        for lang in ("en", "zh"):
            generic = reflection("light", quick(source="other"), lang)[3]
            for body_note in ("I barely slept last night.", "我昨晚没睡好。"):
                body_action = reflection("light", quick(source="body"), lang)[3]
                self.assertEqual(reflection("light", quick(source="other", detail=body_note), lang)[3], body_action)
            for note in ("My friend is tired.", 'She said “I barely slept.”',
                         "我不是因为我昨晚没睡好才烦。", "I barely slept, but my assignment is due too."):
                self.assertEqual(reflection("light", quick(source="other", detail=note), lang)[3], generic)
            with_note = quick(need="be understood", detail="No one has read my draft.")
            self.assertNotEqual(reflection("light", with_note, lang)[3], reflection("light", quick(need="be understood"), lang)[3])

    def test_independent_branches_do_not_repeat_result(self):
        # Every direction, support style and candidate action across every context.
        cases = [("light", quick(source=src, need=need)) for src, need in itertools.product(OPTIONS["source"], OPTIONS["need"])]
        cases += [("deep", deep(state=state, scene=scene, support=need)) for state, scene, need in itertools.product(
            OPTIONS["state"], OPTIONS["scene"], OPTIONS["support"])]
        for mode, a in cases:
            for lang, variant in itertools.product(("en", "zh"), ("default", "alternate")):
                bodies = {body for _, body in reflection(mode, a, lang, variant)}
                branches = {follow_up(mode, a, lang, k, variant) for k in ("understand", "action", "trigger", "express")}
                self.assertEqual(len(branches), 4)
                self.assertFalse(branches.intersection(bodies))
                self.assertNotIn("___", follow_up(mode, a, lang, "trigger", variant))
                self.assertIn("3.", follow_up(mode, a, lang, "trigger", variant))

    def test_end_immediately_or_after_action_without_claiming_completion(self):
        for mode, a in (("light", quick()), ("deep", deep())):
            for lang in ("en", "zh"):
                self.assertIn(reflection(mode, a, lang)[3][1], summary(mode, a, lang))
                self.assertIn(follow_up(mode, a, lang, "action"), summary(mode, a, lang, ("understand", "action")))

    def test_drafts_do_not_preselect_inputs_and_optional_fields_can_be_absent(self):
        for mode, a, optional in (("light", quick(), "signal"), ("deep", deep(), "feeling")):
            self.assertEqual(default_answers(mode), {"intensity": None, "detail": "", "feeling_word": ""})
            a.pop(optional, None)
            reflection(mode, a, "en")
            a[optional] = None
            follow_up(mode, a, "zh", "trigger")

    def test_concrete_note_changes_the_actual_action(self):
        for note in ("My math homework and a presentation are due tomorrow.", "我的数学作业和展示明天截止。"):
            for lang, math, slide in (("en", "math homework", "presentation"), ("zh", "数学作业", "展示")):
                a = quick(detail=note, signal="scrolling away")
                action = reflection("light", a, lang)[3][1]
                self.assertIn(math, action)
                self.assertIn(slide, follow_up("light", a, lang, "action"))
                self.assertNotIn(note, action)
        conflict = quick(source="relationship", detail="We had an argument yesterday.")
        waiting = quick(source="relationship", detail="My friend hasn't replied.")
        self.assertNotEqual(reflection("light", conflict, "en")[3], reflection("light", waiting, "en")[3])
        for note in ("I don't have math homework.", "She said my math homework is due.", "不是数学作业让我烦。"):
            self.assertNotIn("Open the math", reflection("light", quick(detail=note), "en")[3][1])

    def test_intensity_emotion_and_signal_reduce_the_action_burden(self):
        baseline = reflection("light", quick(intensity=2), "en")[3][1]
        for changes in ({"intensity": 5}, {"intensity": 2, "feeling": "tired"},
                        {"intensity": 2, "signal": "scrolling away"}, {"intensity": 2, "feeling": "afraid"}):
            self.assertNotEqual(baseline, reflection("light", quick(**changes), "en")[3][1])

    def test_custom_and_uncertain_words_are_respected(self):
        for lang in ("en", "zh"):
            a = quick(feeling="my own words", feeling_word="闷闷的 / unsettled", source="not sure")
            self.assertIn(a["feeling_word"], reflection("light", a, lang)[0][1])
            self.assertIn(a["feeling_word"], follow_up("light", a, lang, "express"))
            self.assertIn(a["feeling_word"], summary("light", a, lang))
            reflection("deep", deep(state="not sure", scene="not sure"), lang)


if __name__ == "__main__":
    unittest.main()
