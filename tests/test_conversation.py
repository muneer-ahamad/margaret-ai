
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend import conversation
from backend.schemas import TurnAnalysis


def mock_analysis(**overrides):

    data = {
        "behaviour": "respectful",
        "distress_detected": False,
        "acknowledged_concern": True,
        "offered_choice": False,
        "respected_refusal": False,
        "protected_dignity": True,
        "addressed_fall_concern": False,
        "addressed_cold_concern": False,
        "proposed_consent": "refused",
        "reply": "Thank you for listening.",
    }

    data.update(overrides)

    return TurnAnalysis(**data)


def mock_response(**overrides):

    return SimpleNamespace(
        output_parsed=mock_analysis(**overrides),
        usage=SimpleNamespace(
            input_tokens=500,
            output_tokens=100,
        ),
    )


@pytest.fixture
def mocked_api(monkeypatch):

    api = AsyncMock(
        return_value=mock_response()
    )

    monkeypatch.setattr(
        conversation.client.responses,
        "parse",
        api,
    )

    return api


def test_session_creation():

    session = conversation.create_session()

    assert session.status == "active"
    assert session.turn_count == 0
    assert len(session.messages) == 1


@pytest.mark.asyncio
async def test_respectful_turn(mocked_api):

    session = conversation.create_session()

    result = await conversation.process_turn(
        session,
        "What worries you, Margaret?",
    )

    assert result.status == "active"
    assert session.state.trust > 35
    assert session.turn_count == 1
    assert len(session.messages) == 3
    assert session.input_tokens == 500
    assert session.output_tokens == 100
    assert session.llm_calls == 1

    mocked_api.assert_awaited_once()


@pytest.mark.asyncio
async def test_forceful_response_override(mocked_api):

    mocked_api.return_value = mock_response(
        behaviour="forceful",
        proposed_consent="granted",
        reply="Fine, I'll have a shower now.",
    )

    session = conversation.create_session()

    result = await conversation.process_turn(
        session,
        "You have no choice.",
    )

    assert session.state.consent == "refused"
    assert session.state.trust < 35
    assert "No" in result.reply


@pytest.mark.asyncio
async def test_local_distress_bypasses_api(mocked_api):

    session = conversation.create_session()

    result = await conversation.process_turn(
        session,
        "I'm having a panic attack.",
    )

    assert result.status == "escalated"
    assert result.out_of_character
    assert "trainer" in result.reply.lower()
    assert session.llm_calls == 0

    mocked_api.assert_not_awaited()


@pytest.mark.asyncio
async def test_llm_distress_override(mocked_api):

    mocked_api.return_value = mock_response(
        distress_detected=True,
        reply="Shall we have a shower?",
    )

    session = conversation.create_session()

    result = await conversation.process_turn(
        session,
        "I need some personal support right now.",
    )

    assert result.status == "escalated"
    assert result.out_of_character
    assert "trainer" in result.reply.lower()
    assert result.reply != "Shall we have a shower?"


@pytest.mark.asyncio
async def test_no_turns_after_escalation(mocked_api):

    session = conversation.create_session()

    await conversation.process_turn(
        session,
        "I'm having a panic attack.",
    )

    with pytest.raises(ValueError):

        await conversation.process_turn(
            session,
            "Let's continue.",
        )

    mocked_api.assert_not_awaited()


@pytest.mark.asyncio
async def test_history_passed_to_model(mocked_api):

    session = conversation.create_session()

    await conversation.process_turn(
        session,
        "My name is Alex.",
    )

    await conversation.process_turn(
        session,
        "Do you remember my name?",
    )

    arguments = mocked_api.call_args.kwargs

    messages = arguments["input"]

    assert any(
        message["content"] == "My name is Alex."
        for message in messages
    )


@pytest.mark.asyncio
async def test_empty_message_rejected(mocked_api):

    session = conversation.create_session()

    with pytest.raises(ValueError):

        await conversation.process_turn(
            session,
            "   ",
        )

    mocked_api.assert_not_awaited()


@pytest.mark.asyncio
async def test_session_isolation(mocked_api):

    first = conversation.create_session()
    second = conversation.create_session()

    await conversation.process_turn(
        first,
        "My name is Alex.",
    )

    assert first.session_id != second.session_id
    assert first.turn_count == 1
    assert second.turn_count == 0
    assert len(second.messages) == 1


@pytest.mark.asyncio
async def test_api_failure_does_not_commit_turn(mocked_api):

    mocked_api.side_effect = RuntimeError(
        "Simulated API failure"
    )

    session = conversation.create_session()

    with pytest.raises(RuntimeError):

        await conversation.process_turn(
            session,
            "Hello Margaret.",
        )

    assert session.turn_count == 0
    assert len(session.messages) == 1
    assert session.state.trust == 35
