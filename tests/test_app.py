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
        ready = patch.object(model_support, "provider_ready", return_value=True)
        self.ready = ready.start()
        self.addCleanup(ready.stop)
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
        self.app.slider[0].set_value(4).run()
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

    def test_unavailable_provider_has_no_feature_or_privacy_claims(self):
        self.ready.return_value = False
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
