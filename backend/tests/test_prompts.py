from generation.prompts import SYSTEM_PROMPT, build_user_content


def test_build_user_content_without_conversation_context_has_no_history_block() -> None:
    content = build_user_content(query="What is a contract of indemnity?", retrieved_sources=[])
    assert "CONVERSATION_HISTORY" not in content


def test_build_user_content_wraps_conversation_context_with_wrap_untrusted() -> None:
    """Part C exit criteria: wrap_untrusted() must be confirmed applied to conversation
    history in the follow-up prompt — checked directly, not assumed."""
    content = build_user_content(
        query="What if my landlord refuses?",
        retrieved_sources=[],
        conversation_context="User asked: UNIQUE_MARKER_PRIOR_QUESTION",
    )
    assert "<<<CONVERSATION_HISTORY>>>" in content
    assert "<<<END_CONVERSATION_HISTORY>>>" in content
    start = content.index("<<<CONVERSATION_HISTORY>>>")
    end = content.index("<<<END_CONVERSATION_HISTORY>>>")
    assert start < content.index("UNIQUE_MARKER_PRIOR_QUESTION") < end
    # The conversation history block must come before the current question,
    # and must not itself be mistaken for the current question's own block.
    assert content.index("<<<USER_QUESTION>>>") > end


def test_system_prompt_tells_the_model_conversation_history_is_not_a_citation_source() -> None:
    assert "CONVERSATION_HISTORY" in SYSTEM_PROMPT
    assert "never a source of facts or citations" in SYSTEM_PROMPT
