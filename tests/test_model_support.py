"""Check provider calls without credentials or outbound traffic."""
import json
import unittest
from unittest.mock import MagicMock, patch

import model_support


class ActionSelectionTests(unittest.TestCase):
    def setUp(self):
        self.answers = {"source": "task", "need": "one small step", "detail": "Two drafts due."}
        self.candidates = ["Write one line.", "List what is due today."]

    def test_models_can_only_choose_a_supplied_action(self):
        for provider, factory in [("Claude", "get_anthropic_client"), ("DeepSeek", "get_deepseek_client"),
                                  ("Zhipu", "get_zhipu_client")]:
            with self.subTest(provider=provider), patch.object(model_support, factory) as factory_mock:
                client = factory_mock.return_value
                client.__enter__.return_value = client
                if provider == "Claude":
                    request = client.messages.create
                    request.return_value.content = [MagicMock(text="B")]
                else:
                    request = client.chat.completions.create
                    request.return_value.choices[0].message.content = " B\n"
                self.assertEqual(model_support.select_action(provider, self.answers),
                                 ("alternate", provider))
                messages = request.call_args.kwargs["messages"]
                payload = json.loads(messages[-1]["content"])
                self.assertEqual(payload["answers"], {"source": "task", "need": "one small step"})
                self.assertNotEqual(payload["A"], payload["B"])
                self.assertNotIn("Two drafts due.", messages[-1]["content"])
                factory_mock.return_value.__exit__.assert_called_once()

    def test_failed_incomplete_or_unexpected_outputs_use_rules(self):
        with patch.object(model_support, "get_deepseek_client") as factory:
            request = factory.return_value.chat.completions.create
            for invalid in [None, "", "C", "A and here is an unrequested diagnosis"]:
                with self.subTest(value=invalid):
                    request.return_value.choices[0].message.content = invalid
                    self.assertEqual(model_support.select_action("DeepSeek", self.answers),
                                     ("default", "fallback"))
            for error in (TimeoutError(), ConnectionError(), RuntimeError("429 quota exhausted")):
                request.side_effect = error
                self.assertEqual(model_support.select_action("DeepSeek", self.answers),
                                 ("default", "fallback"))

    def test_no_provider(self):
        with patch.multiple(model_support, ANTHROPIC_API_KEY=None, DEEPSEEK_API_KEY=None, ZHIPU_API_KEY=None):
            self.assertIsNone(model_support.configured_provider())


    def test_only_allowlisted_choices_can_leave_the_app(self):
        answers = {**self.answers, "feeling": "my own words", "feeling_word": "Private Name",
                   "history": "old conversation", "school": "Private school", "ip": "192.0.2.1",
                   "source": "untrusted input", "intensity": 5, "signal": "thoughts get loud"}
        self.assertEqual(model_support.model_answers(answers),
                         {"need": "one small step", "intensity": 5, "signal": "thoughts get loud"})
        with patch.object(model_support, "get_anthropic_client") as factory:
            client = factory.return_value.__enter__.return_value
            client.messages.create.return_value.content = [MagicMock(text="A")]
            model_support.select_action("Claude", answers)
            payload = client.messages.create.call_args.kwargs["messages"][-1]["content"]
            for forbidden in ("Private", "old conversation", "192.0.2.1", "untrusted", "Two drafts"):
                self.assertNotIn(forbidden, payload)
            self.assertLessEqual(factory.call_args.kwargs["timeout"], 8)
