"""Model-free unit tests for Week 6 group-chat tools, schema, and LLM client config.

Zero live API calls: all checks run locally using deterministic fixtures and mocks.
Compatible with both ``python3 -m unittest`` and ``pytest``.
"""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from src.group_chat_tools import (
    DECISION_SCHEMA,
    TEST_CHATS,
    dispatch_tool,
    get_chat_thread,
    is_valid_decision_payload,
    normalize_whitespace,
    validate_decision_payload,
    verify_quote,
)
from src.llm_client import (
    LLMConfig,
    build_client,
    build_completion_kwargs,
    chat_completion,
    resolve_api_key,
)


class TestGroupChatTools(unittest.TestCase):
    """Tests for thread lookup, verbatim quote verification, and Unicode handling."""

    def test_all_six_week5_week6_threads_present(self) -> None:
        self.assertEqual(sorted(TEST_CHATS.keys()), ["T1", "T2", "T3", "T4", "T5", "T6"])

    def test_valid_verbatim_quote_passes(self) -> None:
        result = verify_quote("T2", "Seyi: Agreed, Venue B it is.")
        self.assertEqual(result["status"], "VERIFIED")
        self.assertTrue(result["verified"])
        self.assertEqual(result["thread_id"], "T2")

    def test_valid_quote_case_insensitive_and_lowercase_thread_id(self) -> None:
        result = verify_quote("t1", "sunday 6pm it is then.")
        self.assertEqual(result["status"], "VERIFIED")
        self.assertTrue(result["verified"])

    def test_paraphrased_or_invalid_quote_fails(self) -> None:
        paraphrased = verify_quote("T2", "Seyi confirmed they will book Venue B.")
        self.assertEqual(paraphrased["status"], "QUOTE_MISMATCH")
        self.assertFalse(paraphrased["verified"])

        empty = verify_quote("T2", "   \u202f  ")
        self.assertEqual(empty["status"], "QUOTE_MISMATCH")
        self.assertFalse(empty["verified"])

    def test_unicode_narrow_nobreak_space_normalization(self) -> None:
        # Week 5 caught '\u202f' (narrow no-break space) inside "VENUE\u202fB".
        self.assertEqual(normalize_whitespace("VENUE\u202fB"), "VENUE B")
        self.assertEqual(normalize_whitespace("  SUNDAY\u00a0\t6PM\n"), "SUNDAY 6PM")

        result = verify_quote("T2", "Seyi: Agreed,  Venue\u202fB   it is.")
        self.assertEqual(result["status"], "VERIFIED")
        self.assertTrue(result["verified"])
        self.assertEqual(result["normalized_quote"], "Seyi: Agreed, Venue B it is.")

    def test_missing_thread_t99_returns_not_found_not_no_decision(self) -> None:
        thread_res = get_chat_thread("T99")
        self.assertEqual(thread_res["status"], "NOT_FOUND")
        self.assertEqual(thread_res["outcome"], "NOT_FOUND")
        self.assertEqual(thread_res["error_code"], "NOT_FOUND")
        self.assertNotEqual(thread_res["outcome"], "NO_DECISION")
        self.assertIn("T1", thread_res["valid_ids"])

        quote_res = verify_quote("T99", "Any quote")
        self.assertEqual(quote_res["status"], "NOT_FOUND")
        self.assertEqual(quote_res["error_code"], "NOT_FOUND")
        self.assertFalse(quote_res["verified"])

    def test_unresolved_thread_t3_is_distinct_from_not_found(self) -> None:
        thread_res = get_chat_thread("T3")
        self.assertEqual(thread_res["status"], "OK")
        self.assertEqual(thread_res["thread_id"], "T3")
        self.assertIn("wait for the quote first", thread_res["chat"])

    def test_dispatch_tool_returns_structured_tool_error_on_bad_calls(self) -> None:
        unknown = dispatch_tool("delete_everything", {})
        self.assertEqual(unknown["status"], "TOOL_ERROR")
        self.assertEqual(unknown["error_code"], "UNKNOWN_TOOL")

        bad_args = dispatch_tool("verify_quote", {"thread_id": "T2"})
        self.assertEqual(bad_args["status"], "TOOL_ERROR")
        self.assertEqual(bad_args["error_code"], "EXECUTION_ERROR")


class TestDecisionSchemaValidation(unittest.TestCase):
    """Tests strict JSON schema validation for structured decision payloads."""

    def test_valid_decided_payload_passes(self) -> None:
        payload = {
            "outcome": "DECIDED",
            "proposals": [
                "Bola proposed Venue A",
                "Seyi proposed Venue C",
                "Kemi and Seyi locked Venue B",
            ],
            "is_resolved": True,
            "evidence_quote": "Seyi: Agreed, Venue B it is.",
            "final_decision": "VENUE B",
        }
        self.assertEqual(validate_decision_payload(payload), [])
        self.assertTrue(is_valid_decision_payload(payload))

    def test_valid_no_decision_and_not_found_payloads_pass(self) -> None:
        no_decision = {
            "outcome": "NO_DECISION",
            "proposals": ["Emeka proposed 10000", "Ngozi suggested 5000"],
            "is_resolved": False,
            "evidence_quote": "NONE",
            "final_decision": "NO DECISION",
        }
        not_found = {
            "outcome": "NOT_FOUND",
            "proposals": [],
            "is_resolved": False,
            "evidence_quote": "NONE",
            "final_decision": "NOT_FOUND",
        }
        self.assertEqual(validate_decision_payload(no_decision), [])
        self.assertEqual(validate_decision_payload(not_found), [])

    def test_invalid_payloads_rejected(self) -> None:
        self.assertFalse(DECISION_SCHEMA["additionalProperties"])

        missing_required = {
            "outcome": "DECIDED",
            "proposals": ["Bola proposed Venue A"],
            "is_resolved": True,
            "final_decision": "VENUE B",
        }
        self.assertTrue(len(validate_decision_payload(missing_required)) > 0)

        extra_field = {
            "outcome": "DECIDED",
            "proposals": [],
            "is_resolved": True,
            "evidence_quote": "Seyi: Agreed, Venue B it is.",
            "final_decision": "VENUE B",
            "confidence": 0.99,
        }
        self.assertFalse(is_valid_decision_payload(extra_field))

        wrong_type = {
            "outcome": "DECIDED",
            "proposals": ["ok"],
            "is_resolved": "true",
            "evidence_quote": "Seyi: Agreed, Venue B it is.",
            "final_decision": "VENUE B",
        }
        self.assertFalse(is_valid_decision_payload(wrong_type))

        invalid_outcome = {
            "outcome": "MAYBE",
            "proposals": [],
            "is_resolved": False,
            "evidence_quote": "NONE",
            "final_decision": "NO DECISION",
        }
        self.assertFalse(is_valid_decision_payload(invalid_outcome))


class TestLLMClientConfig(unittest.TestCase):
    """Offline tests for swappable Groq/Ollama client configuration."""

    def test_provider_defaults(self) -> None:
        groq_cfg = LLMConfig(provider="groq")
        self.assertEqual(groq_cfg.model, "openai/gpt-oss-20b")
        self.assertEqual(groq_cfg.base_url, "https://api.groq.com/openai/v1")
        self.assertEqual(groq_cfg.temperature, 0.0)
        self.assertEqual(groq_cfg.reasoning_effort, "low")

        ollama_cfg = LLMConfig(provider="ollama")
        self.assertEqual(ollama_cfg.model, "qwen2.5:3b")
        self.assertEqual(ollama_cfg.base_url, "http://localhost:11434/v1")
        self.assertIsNone(ollama_cfg.reasoning_effort)

    def test_missing_groq_key_raises_clear_error(self) -> None:
        groq_cfg = LLMConfig(provider="groq")
        with self.assertRaises(ValueError):
            resolve_api_key(groq_cfg, env={})

        self.assertEqual(resolve_api_key(LLMConfig(provider="ollama"), env={}), "ollama")

    def test_build_client_and_mocked_completion(self) -> None:
        captured: dict[str, object] = {}

        class FakeOpenAI:
            def __init__(self, *, api_key: str, base_url: str, timeout: float) -> None:
                captured["init"] = (api_key, base_url, timeout)
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(create=self._create)
                )

            def _create(self, **kwargs: object) -> SimpleNamespace:
                captured["create_kwargs"] = kwargs
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="VENUE B"))]
                )

        cfg = LLMConfig(provider="groq")
        fake_client = build_client(cfg, env={"GROQ_API_KEY": "test-key"}, client_cls=FakeOpenAI)
        resp = chat_completion(
            [{"role": "user", "content": "test"}],
            config=cfg,
            client=fake_client,
        )

        self.assertEqual(captured["init"], ("test-key", "https://api.groq.com/openai/v1", 60.0))
        self.assertEqual(resp.choices[0].message.content, "VENUE B")
        self.assertEqual(captured["create_kwargs"]["reasoning_effort"], "low")

        ollama_kwargs = build_completion_kwargs(
            [{"role": "user", "content": "test"}],
            LLMConfig(provider="ollama"),
        )
        self.assertNotIn("reasoning_effort", ollama_kwargs)


if __name__ == "__main__":
    unittest.main()
