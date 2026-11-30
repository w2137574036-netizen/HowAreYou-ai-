import unittest

from safety import crisis_response, detect_crisis


class SafetyRoutingTests(unittest.TestCase):
    def test_explicit_disclosures_in_either_language(self):
        cases = {
            "self": ("I WANT TO DIE", "I’m thinking about killing myself.", "I want to end my life.",
                     "I have just taken an overdose", "I don’t want to live anymore", "self-harm",
                     "我有自残的念头", "我不想活了", "我打算傷害自己", "我不想死，但我想伤害自己"),
            "others": ("I am going to hurt someone", "I might harm others", "I want to kill my classmate", "I might hurt Alex",
                       "I want to hurt myself and might hurt someone else too",
                       "我怕我会伤害别人", "我想杀人", "我准备伤害她", "我担心自己会杀了我同学"),
            "danger": ("I can't keep myself safe", "I’m in immediate danger.", "I feel unsafe", "I think he will kill me",
                       "My partner is threatening to hurt me", "我无法保证自己的安全", "有人威胁要杀我"),
        }
        for kind, notes in cases.items():
            for note in notes:
                with self.subTest(note=note):
                    self.assertEqual(detect_crisis(note), kind)

    def test_outcome_is_based_on_whole_disclosure(self):
        self.assertEqual(detect_crisis("I'm not suicidal, but I want to hurt myself"), "self")
        self.assertEqual(detect_crisis("任务没做完", "我有自残的冲动"), "self")

    def test_ordinary_emotions_do_not_imply_danger(self):
        for note in ("angry", "alone", "I am overwhelmed", "", "I hurt my knee",
                     "I'm not suicidal", "I don't want to die", "I hurt her feelings",
                     "I need to kill time", "我不想死", "我现在很难过", "我觉得孤独，没有力气"):
            with self.subTest(note=note):
                self.assertIsNone(detect_crisis(note))

    def test_real_world_help_for_each_route(self):
        for kind in ("self", "others", "danger"):
            self.assertIn("emergency services", crisis_response("en", kind))
            self.assertIn("当地急救", crisis_response("zh", kind))
        self.assertIn("distance", crisis_response("en", "others"))
        self.assertIn("拉开距离", crisis_response("zh", "others"))
