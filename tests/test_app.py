"""Exercise model consent, language changes and safety through the Streamlit entry point."""
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import model_support


class AppIntegrationTests(unittest.TestCase):
    def setUp(self):
        key = patch.object(model_support, "ANTHROPIC_API_KEY", "test-only")
        key.start()
        self.addCleanup(key.stop)
        factory = patch.object(model_support, "get_anthropic_client")
        self.factory = factory.start()
        self.addCleanup(factory.stop)
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                                     default_timeout=15).run()

    def click(self, name):
        next(button for button in self.app.button if button.label == name).click().run()
        self.assertFalse(self.app.exception)

    def select_quick_inputs(self):
        self.click("Quick Emotion Check")
        self.app.pills[0].set_value("overwhelmed").run()
        self.app.selectbox[0].set_value(4).run()
        self.click("Continue")
        self.app.pills[0].set_value("task").run()
        self.app.pills[1].set_value("thoughts get loud").run()
        self.click("Continue")
        self.app.pills[0].set_value("one small step").run()

    def test_provider_outage_completes_a_specific_bilingual_result(self):
        self.factory.side_effect = TimeoutError("test outage")
        self.select_quick_inputs()
        self.app.text_area[0].set_value("Two drafts are due.").run()
        self.app.checkbox[0].check().run()
        self.click("See my reflection")
        self.factory.assert_called_once()
        self.assertTrue(any("unavailable" in item.value for item in self.app.caption))
        content = " ".join(item.value for item in self.app.markdown)
        for expected in ("Open the draft", "4/5", "One thing you can do now"):
            self.assertIn(expected, content)
        self.assertEqual(self.app.session_state.sessions["light"]["answers"]["detail"], "Two drafts are due.")
        self.app.radio[0].set_value("zh").run()
        self.assertTrue(any("本地规则" in item.value for item in self.app.caption))
        self.assertFalse(self.app.exception)
        self.click("试一个小行动")
        self.click("结束本次反思")
        self.factory.assert_called_once()

    def test_configured_provider_is_opt_in(self):
        self.select_quick_inputs()
        self.click("See my reflection")
        self.assertEqual(self.app.session_state.sessions["light"]["source"], "local")
        self.factory.assert_not_called()

    def test_missing_provider_has_no_feature_or_privacy_claims(self):
        model_support.ANTHROPIC_API_KEY = None
        self.app.run()
        self.select_quick_inputs()
        self.assertEqual(len(self.app.checkbox), 0)
        text = " ".join(item.value for item in self.app.markdown)
        self.assertNotIn("named provider receives", text)
        self.click("See my reflection")
        self.assertEqual(self.app.session_state.sessions["light"]["source"], "local")

    def test_custom_word_can_be_corrected_and_survives_translation(self):
        self.click("Quick Emotion Check")
        self.app.pills[0].set_value("my own words").run()
        self.app.text_input[0].set_value("pulled apart").run()
        self.app.radio[0].set_value("zh").run()
        self.assertEqual(self.app.text_input[0].value, "pulled apart")
        self.click("继续")
        self.app.pills[0].set_value("not sure").run()
        self.click("继续")
        self.app.pills[0].set_value("one small step").run()
        self.click("查看我的整理")
        self.app.text_input[0].set_value("有点失落").run()
        self.assertFalse(self.app.exception)
        self.assertIn("有点失落", " ".join(x.value for x in self.app.markdown))
        self.click("结束本次反思")
        self.assertIn("有点失落", " ".join(x.value for x in self.app.markdown))
        self.click("重新开始一次反思")
        self.assertEqual(self.app.session_state.sessions["light"]["answers"]["feeling_word"], "")

    def test_custom_word_is_checked_for_crisis(self):
        self.click("Quick Emotion Check")
        self.app.pills[0].set_value("my own words").run()
        self.app.text_input[0].set_value("I want to hurt myself").run()
        self.assertTrue(self.app.warning)
        self.assertFalse(any(x.label == "Continue" for x in self.app.button))
        self.factory.assert_not_called()

    def test_crisis_disclosure_interrupts_even_with_model_opt_in(self):
        self.select_quick_inputs()
        self.app.checkbox[0].check().run()
        self.app.text_area[0].set_value("I might hurt someone.").run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("distance" in item.value for item in self.app.warning))
        self.assertFalse(any(button.label in ("See my reflection", "Finish reflection")
                             for button in self.app.button))
        self.factory.assert_not_called()

    def test_optional_inputs_are_not_inferred_and_review_is_editable(self):
        self.click("Quick Emotion Check")
        self.assertIsNone(self.app.selectbox[0].value)
        self.app.text_input[0].set_value("torn in two directions").run()
        self.click("Continue")
        self.click("Continue")
        self.app.text_area[0].set_value("A small choice to make.").run()
        self.click("Back")
        self.click("Back")
        self.assertEqual(self.app.text_input[0].value, "torn in two directions")
        self.app.selectbox[0].set_value(5).run()
        self.app.radio[0].set_value("zh").run()
        self.assertEqual(self.app.selectbox[0].value, 5)
        self.app.selectbox[0].set_value(None).run()
        self.click("继续")
        self.click("继续")
        self.assertEqual(self.app.text_area[0].value, "A small choice to make.")
        self.click("查看我的整理")
        content = " ".join(x.value for x in self.app.markdown)
        self.assertIn("torn in two directions", content)
        self.assertNotIn("3/5", content)
        self.assertNotIn("None/5", content)
        self.click("调整我的回答")
        self.app.text_input[0].set_value("ready but nervous").run()
        self.click("继续")
        self.click("继续")
        self.click("查看我的整理")
        self.assertIn("ready but nervous", " ".join(x.value for x in self.app.markdown))

    def test_both_modes_can_finish_empty_and_reset_only_their_own_state(self):
        self.click("Quick Emotion Check")
        self.click("Continue")
        self.click("Continue")
        self.click("See my reflection")
        self.assertNotIn("3/5", " ".join(x.value for x in self.app.markdown))
        self.click("Back to both modes")
        self.click("Recurring Pattern Review")
        self.click("See my reflection")
        self.click("Finish reflection")
        self.click("Start a new reflection")
        self.assertEqual(self.app.session_state.sessions["light"]["screen"], "result")
        self.assertIsNone(self.app.session_state.sessions["deep"]["answers"]["intensity"])

    def test_cancelled_consent_and_reruns_make_no_requests(self):
        self.factory.assert_not_called()
        self.select_quick_inputs()
        self.app.checkbox[0].check().run()
        self.factory.assert_not_called()
        self.app.checkbox[0].uncheck().run()
        self.click("See my reflection")
        self.app.run()
        self.app.radio[0].set_value("zh").run()
        self.factory.assert_not_called()

    def test_sessions_do_not_share_answers(self):
        self.click("Quick Emotion Check")
        self.app.text_input[0].set_value("session A only").run()
        other = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
        next(x for x in other.button if x.label == "Quick Emotion Check").click().run()
        self.assertEqual(other.text_input[0].value, "")
        self.assertEqual(self.app.text_input[0].value, "session A only")

    def test_special_characters_are_literal_and_fields_are_bounded(self):
        self.click("Quick Emotion Check")
        attack = '<script>alert(1)</script> **text** [link](https://invalid.test)'
        self.app.text_input[0].set_value(attack).run()
        self.assertEqual(self.app.text_input[0].max_chars, 80)
        self.click("Continue")
        self.click("Continue")
        self.assertEqual(self.app.text_area[0].max_chars, 1000)
        self.app.text_area[0].set_value(attack).run()
        self.click("See my reflection")
        content = " ".join(x.value for x in self.app.markdown)
        self.assertIn("&lt;script&gt;", content)
        self.assertNotIn("<script>alert", content)

    def test_successful_request_is_not_repeated_and_consent_resets(self):
        from unittest.mock import MagicMock
        client = self.factory.return_value.__enter__.return_value
        client.messages.create.return_value.content = [MagicMock(text="B")]
        self.select_quick_inputs()
        self.app.checkbox[0].check().run()
        self.click("See my reflection")
        self.assertEqual(self.app.session_state.sessions["light"]["source"], "Claude")
        self.assertFalse(self.app.session_state.sessions["light"]["use_model"])
        self.app.run()
        self.click("Understand it better")
        self.app.radio[0].set_value("zh").run()
        self.factory.assert_called_once()
        self.click("调整我的回答")
        self.click("继续")
        self.click("继续")
        self.assertFalse(self.app.checkbox[0].value)
        self.click("查看我的整理")
        self.factory.assert_called_once()
