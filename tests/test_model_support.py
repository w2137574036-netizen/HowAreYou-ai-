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
                self.assertEqual(model_support.select_action(provider, self.answers, self.candidates),
                                 ("alternate", provider))
                messages = request.call_args.kwargs["messages"]
                payload = json.loads(messages[-1]["content"])
                self.assertEqual(payload, {"answers": self.answers, "A": self.candidates[0],
                                           "B": self.candidates[1]})
                factory_mock.return_value.__exit__.assert_called_once()

    def test_failed_incomplete_or_unexpected_outputs_use_rules(self):
        with patch.object(model_support, "get_deepseek_client") as factory:
            request = factory.return_value.chat.completions.create
            for invalid in [None, "", "C", "A and here is an unrequested diagnosis"]:
                with self.subTest(value=invalid):
                    request.return_value.choices[0].message.content = invalid
                    self.assertEqual(model_support.select_action("DeepSeek", self.answers, self.candidates),
                                     ("default", "fallback"))
            request.side_effect = TimeoutError()
            self.assertEqual(model_support.select_action("DeepSeek", self.answers, self.candidates),
                             ("default", "fallback"))

    def test_no_provider(self):
        with patch.multiple(model_support, ANTHROPIC_API_KEY=None, DEEPSEEK_API_KEY=None, ZHIPU_API_KEY=None):
            self.assertIsNone(model_support.configured_provider())
            self.assertIsNone(model_support.available_provider())

    def test_readiness_uses_no_user_data_and_hides_failed_service(self):
        model_support.provider_ready.clear()
        self.addCleanup(model_support.provider_ready.clear)
        with patch.object(model_support, "select_action", return_value=("default", "fallback")) as select:
            self.assertFalse(model_support.provider_ready("Claude"))
            self.assertEqual(select.call_args.args[1], {})
            self.assertEqual(select.call_args.kwargs["timeout"], 5)
        with patch.object(model_support, "configured_provider", return_value="Claude"), \
             patch.object(model_support, "provider_ready", return_value=False):
            self.assertIsNone(model_support.available_provider())
