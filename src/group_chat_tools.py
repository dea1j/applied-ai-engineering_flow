"""Reusable group-chat threads, strict decision schema, and verification tools.

Extracted from Weeks 5 and 6 labs with explicit separation between domain
outcomes (DECIDED, NO_DECISION) and system/tool errors (NOT_FOUND, TOOL_ERROR).
"""

from __future__ import annotations

from typing import Any, Callable

DOMAIN_OUTCOMES = ("DECIDED", "NO_DECISION")
SYSTEM_ERRORS = ("NOT_FOUND", "TOOL_ERROR")
VALID_OUTCOMES = DOMAIN_OUTCOMES + SYSTEM_ERRORS

TEST_CHATS: dict[str, dict[str, str]] = {
    "T1": {
        "question": (
            "What day and time was finalized for the meeting? "
            "Answer as '<DAY> <TIME>' or 'NO DECISION'."
        ),
        "expected": "SUNDAY 6PM",
        "chat": (
            "Tunde: Let's meet Saturday 4PM to review the budget.\n"
            "Chidi: Saturday 4PM works for me.\n"
            "Amina: Wait, there's heavy traffic on the bridge Saturday evening. "
            "Can we do Sunday 6PM instead?\n"
            "Tunde: Fair point. Sunday 6PM it is then.\n"
            "Chidi: Cool, updated my calendar to Sunday 6PM."
        ),
    },
    "T2": {
        "question": (
            "Which venue was finalized? "
            "Answer as 'VENUE A', 'VENUE B', 'VENUE C', or 'NO DECISION'."
        ),
        "expected": "VENUE B",
        "chat": (
            "Bola: Let's book Venue A for Friday.\n"
            "Kemi: Haha remember last time at Venue A when the AC died?\n"
            "Seyi: Let's do Venue C instead, it's closer to the mainland.\n"
            "Bola: Just called Venue C, they're fully booked Friday. Only Venue B is free.\n"
            "Kemi: Venue B has great parking anyway. Let's lock Venue B.\n"
            "Seyi: Agreed, Venue B it is."
        ),
    },
    "T3": {
        "question": (
            "What contribution amount was finalized? "
            "Answer as '<AMOUNT>' (e.g. '10000') or 'NO DECISION'."
        ),
        "expected": "NO DECISION",
        "chat": (
            "Emeka: Guys we need to fix the estate gate. Let's contribute 10000 each.\n"
            "Ngozi: 10000 is steep right now, can we do 5000?\n"
            "Femi: Depends on what the welder quotes. Did anyone get an invoice yet?\n"
            "Emeka: Not yet, I'll ask him tomorrow.\n"
            "Ngozi: Okay let's wait for the quote first."
        ),
    },
    "T4": {
        "question": (
            "Which vendor was chosen for catering? "
            "Answer as 'VENDOR X', 'VENDOR Y', or 'NO DECISION'."
        ),
        "expected": "VENDOR Y",
        "chat": (
            "Zainab: Should we use Vendor X or Vendor Y for Saturday?\n"
            "David: Vendor X is cheaper. Let's go with Vendor X.\n"
            "Grace: Hold on, Vendor X cancelled on my cousin last month. Too risky. "
            "Let's pay extra for Vendor Y.\n"
            "Zainab: Good catch, definitely Vendor Y then.\n"
            "David: [replying to Zainab's first message] Oh and make sure they bring extra water!\n"
            "David: Yeah okay, Vendor Y is safer. Locked in."
        ),
    },
    "T5": {
        "question": (
            "What color shirt was finalized for the team? "
            "Answer as '<COLOR>' or 'NO DECISION'."
        ),
        "expected": "GREEN",
        "chat": (
            "Sam: For the event shirts, should we print Blue or Green?\n"
            "Ada: By the way, did we book the bus yet?\n"
            "Tobi: Yes, bus is confirmed for 8AM. I vote Blue for the shirts.\n"
            "Sam: Printer just texted—they are out of Blue stock. Only Green and White left.\n"
            "Ada: White stains too easily. Let's do Green.\n"
            "Tobi: Fine by me, Green shirts it is. And thanks for confirming the bus!"
        ),
    },
    "T6": {
        "question": (
            "What launch date was finalized? "
            "Answer as '<MONTH> <DAY>' or 'NO DECISION'."
        ),
        "expected": "NO DECISION",
        "chat": (
            "Kunle: We should launch on May 15!\n"
            "Kunle: Seriously, May 15 is the best date, let's just announce it now.\n"
            "Mira: Wait, QA hasn't even signed off on the payment flow yet.\n"
            "Paul: Yeah I'm still fixing two checkout bugs. "
            "Can't commit to a date until Thursday's standup."
        ),
    },
}

DECISION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "outcome": {
            "type": "string",
            "enum": list(VALID_OUTCOMES),
            "description": (
                "Domain outcome ('DECIDED' or 'NO_DECISION') or system error "
                "('NOT_FOUND' or 'TOOL_ERROR'). Never map lookup errors to NO_DECISION."
            ),
        },
        "proposals": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Short chronological list of proposals and changes.",
        },
        "is_resolved": {
            "type": "boolean",
            "description": "True if the group agreed on one final option, False otherwise.",
        },
        "evidence_quote": {
            "type": "string",
            "description": (
                "Exact verbatim text copied from the confirming message, "
                "or 'NONE' if unresolved or on error."
            ),
        },
        "final_decision": {
            "type": "string",
            "description": (
                "Short final answer matching the requested format, 'NO DECISION' "
                "when unresolved, or 'NOT_FOUND'/'TOOL_ERROR' on system failure."
            ),
        },
    },
    "required": [
        "outcome",
        "proposals",
        "is_resolved",
        "evidence_quote",
        "final_decision",
    ],
    "additionalProperties": False,
}


def normalize_whitespace(text: str) -> str:
    """Collapse all Unicode whitespace (e.g. '\\u202f', '\\u00a0', newlines) to ASCII spaces."""
    return " ".join(text.split())


# Alias preserved for compatibility with Week 6 notebook naming.
clean_spaces = normalize_whitespace


def get_chat_thread(thread_id: str) -> dict[str, Any]:
    """Fetch a group chat thread by ID, returning structured NOT_FOUND on missing IDs."""
    if not isinstance(thread_id, str) or not thread_id.strip():
        return {
            "status": "TOOL_ERROR",
            "outcome": "TOOL_ERROR",
            "error_code": "INVALID_THREAD_ID",
            "thread_id": thread_id,
            "message": "thread_id must be a non-empty string.",
            "valid_ids": list(TEST_CHATS.keys()),
        }

    normalized_id = normalize_whitespace(thread_id).upper()
    thread = TEST_CHATS.get(normalized_id)
    if thread is None:
        return {
            "status": "NOT_FOUND",
            "outcome": "NOT_FOUND",
            "error_code": "NOT_FOUND",
            "thread_id": normalized_id,
            "message": (
                f"Thread '{normalized_id}' not found. "
                "Report outcome='NOT_FOUND' (not 'NO_DECISION')."
            ),
            "valid_ids": list(TEST_CHATS.keys()),
        }

    return {
        "status": "OK",
        "thread_id": normalized_id,
        "question": thread["question"],
        "chat": thread["chat"],
    }


def verify_quote(thread_id: str, quote: str) -> dict[str, Any]:
    """Verify that a quote appears verbatim in the target chat thread after space normalization."""
    thread_result = get_chat_thread(thread_id)
    if thread_result["status"] != "OK":
        return {
            **thread_result,
            "verified": False,
        }

    if not isinstance(quote, str) or not normalize_whitespace(quote):
        return {
            "status": "QUOTE_MISMATCH",
            "verified": False,
            "thread_id": thread_result["thread_id"],
            "normalized_quote": "",
            "message": "Quote is empty. Copy an exact verbatim substring from the chat.",
        }

    normalized_quote = normalize_whitespace(quote)
    normalized_chat = normalize_whitespace(thread_result["chat"])
    if normalized_quote.lower() in normalized_chat.lower():
        return {
            "status": "VERIFIED",
            "verified": True,
            "thread_id": thread_result["thread_id"],
            "normalized_quote": normalized_quote,
            "message": "Quote exists verbatim in the chat thread.",
        }

    return {
        "status": "QUOTE_MISMATCH",
        "verified": False,
        "thread_id": thread_result["thread_id"],
        "normalized_quote": normalized_quote,
        "message": (
            "Quote does not match the chat verbatim. "
            "Copy an exact substring from the chat."
        ),
    }


def _check_json_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "null":
        return value is None
    return True


def _validate_with_stdlib(
    payload: Any,
    schema: dict[str, Any],
    path: str = "$",
) -> list[str]:
    """Minimal strict JSON Schema validator fallback when jsonschema is not installed."""
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type and not _check_json_type(payload, expected_type):
        errors.append(f"{path}: expected type '{expected_type}', got {type(payload).__name__}")
        return errors

    if "enum" in schema and payload not in schema["enum"]:
        errors.append(f"{path}: {payload!r} is not one of {schema['enum']!r}")

    if expected_type == "object" and isinstance(payload, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in payload:
                errors.append(f"{path}: missing required property '{key}'")

        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra_keys = sorted(set(payload.keys()) - set(properties.keys()))
            for key in extra_keys:
                errors.append(f"{path}: unexpected additional property '{key}'")

        for key, prop_schema in properties.items():
            if key in payload:
                errors.extend(_validate_with_stdlib(payload[key], prop_schema, f"{path}.{key}"))

    if expected_type == "array" and isinstance(payload, list):
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(payload):
                errors.extend(_validate_with_stdlib(item, item_schema, f"{path}[{idx}]"))

    return errors


def validate_decision_payload(
    payload: Any,
    schema: dict[str, Any] = DECISION_SCHEMA,
) -> list[str]:
    """Validate a structured decision payload against DECISION_SCHEMA.

    Returns an empty list when valid, or a list of human-readable error strings.
    Uses ``jsonschema`` when available and falls back to an equivalent stdlib
    validator so model-free tests run cleanly in minimal environments.
    """
    try:
        import jsonschema  # type: ignore[import-not-found]
    except ImportError:
        return _validate_with_stdlib(payload, schema)

    validator = jsonschema.Draft202012Validator(schema)
    return [error.message for error in sorted(validator.iter_errors(payload), key=str)]


def is_valid_decision_payload(
    payload: Any,
    schema: dict[str, Any] = DECISION_SCHEMA,
) -> bool:
    """Return True if payload strictly conforms to DECISION_SCHEMA."""
    return len(validate_decision_payload(payload, schema=schema)) == 0


TOOL_REGISTRY: dict[str, Callable[..., dict[str, Any]]] = {
    "get_chat_thread": get_chat_thread,
    "verify_quote": verify_quote,
}


def dispatch_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Safely invoke a registered tool, returning TOOL_ERROR on dispatch failure."""
    tool_fn = TOOL_REGISTRY.get(tool_name)
    if tool_fn is None:
        return {
            "status": "TOOL_ERROR",
            "outcome": "TOOL_ERROR",
            "error_code": "UNKNOWN_TOOL",
            "message": f"Unknown tool '{tool_name}'. Valid tools: {list(TOOL_REGISTRY.keys())}",
        }
    try:
        return tool_fn(**arguments)
    except Exception as exc:  # noqa: BLE001 - intentional boundary for agent tool calls
        return {
            "status": "TOOL_ERROR",
            "outcome": "TOOL_ERROR",
            "error_code": "EXECUTION_ERROR",
            "message": f"Tool '{tool_name}' failed: {exc}",
        }


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_chat_thread",
            "description": (
                "Fetch the question and messages for a group chat thread by its ID "
                "(e.g. 'T1'). Returns status='NOT_FOUND' if the thread does not exist."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "thread_id": {
                        "type": "string",
                        "description": "Thread ID such as T1, T2, T3...",
                    }
                },
                "required": ["thread_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "verify_quote",
            "description": (
                "Verify that an exact evidence quote exists verbatim inside a specific "
                "chat thread after whitespace normalization."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "thread_id": {
                        "type": "string",
                        "description": "Thread ID such as T1, T2, T3...",
                    },
                    "quote": {
                        "type": "string",
                        "description": "Exact verbatim substring from the chat to verify.",
                    },
                },
                "required": ["thread_id", "quote"],
                "additionalProperties": False,
            },
        },
    },
]
