"""Human EIR handoff cards: the mentor's request_human creates one card per open issue; the team records the status,
the outcome and its source; the mentor is told and sees resolved handoffs as the team's current decisions."""
import pytest

from eir import actions, memory, serde
from eir.coach.scripted import ScriptedCoach
from eir.llm import ToolCall
from eir.migrate import upgrade
from eir.models import Message, ReferralSource, ReferralStatus, Venture
from eir.seed import demo_ventures
from eir.tools import ToolBox


def campus():
    return next(x for x in demo_ventures() if x.id == "V-CAMPUS")


def member(v):
    return v.members[0].id


def test_request_human_creates_one_card_per_open_issue():
    v = campus()
    msg = Message("m2", "Ava wants 70% of the equity", mentor=v.lead_mode)
    v.conversation.append(msg)
    box = ToolBox(v, refs={"m1": msg.id})
    result = box.call(ToolCall("t", "request_human", {"topic": "Founder equity split", "reason": "hard to undo",
                                                      "key_points": ["Ava proposes 70%", "Liam is part time"],
                                                      "question": "How should commitment shape the split?"}))
    assert "handoff card" in result and box.handoff == "Founder equity split"
    r = actions.add_referral(v, box.handoff, box.handoff_points, box.handoff_question)
    assert r.key_points == ["Ava proposes 70%", "Liam is part time"] and r.question.startswith("How should")
    assert actions.add_referral(v, "founder equity split") is r  # the same open issue is not handed off twice
    assert v.handoff == "Founder equity split" and len(v.open_referrals()) == 1


def test_resolving_needs_an_outcome_and_keeps_its_source():
    v = campus()
    r = actions.add_referral(v, "Founder equity split")
    with pytest.raises(ValueError):
        actions.update_referral(v, r.id, member(v), ReferralStatus.RESOLVED, "  ")
    actions.update_referral(v, r.id, member(v), ReferralStatus.CONTACTED)
    assert v.handoff == "Founder equity split"  # still open: the card stays
    actions.update_referral(v, r.id, member(v), ReferralStatus.RESOLVED, "50/50 with 4-year vesting",
                            ReferralSource.EIR)
    assert not r.open and r.source == ReferralSource.EIR and v.handoff is None
    assert any("handoff resolved" in e.text for e in v.timeline)


def test_only_members_update_a_card():
    v = campus()
    r = actions.add_referral(v, "Founder equity split")
    with pytest.raises(Exception):
        actions.update_referral(v, r.id, "not-a-member", ReferralStatus.CONTACTED)


def test_the_mentor_sees_open_and_resolved_handoffs():
    v = campus()
    a = actions.add_referral(v, "Regulatory pathway (FDA)")
    b = actions.add_referral(v, "Founder equity split")
    actions.update_referral(v, b.id, member(v), ReferralStatus.RESOLVED, "Maya is CEO, 40/30/30", ReferralSource.TEAM)
    context = memory.lead_context(v)
    assert "PENDING HANDOFF to a human EIR: Regulatory pathway (FDA)" in context
    assert "HUMAN EIR HANDOFFS RESOLVED" in context and "Maya is CEO, 40/30/30 (source: Team decision" in context
    assert "PENDING HANDOFF to a human EIR: Founder equity split" not in context
    assert a.open


def test_reporting_tells_the_mentor_and_it_builds_on_the_outcome():
    v = campus()
    r = actions.add_referral(v, "Pricing + liability for stored items")
    reply = actions.report_referral(v, ScriptedCoach(), member(v), r.id, ReferralStatus.RESOLVED,
                                    "Use a waiver; keep $3 for now", ReferralSource.EIR)
    assert "Use a waiver" in reply.text and "EIR feedback" in reply.text
    assert v.conversation[-2].event == f"referral:{r.id}"  # the update is shown in the chat first


def test_cards_survive_saving_and_old_handoffs_become_cards():
    v = campus()
    actions.add_referral(v, "Founder equity split", ["a point"], "a question")
    again = serde.from_dict(Venture, serde.to_dict(v))
    assert again.referrals[0].key_points == ["a point"] and again.referrals[0].status == ReferralStatus.PENDING
    old = campus()
    old.referrals, old.handoff = [], "Regulatory pathway (FDA)"
    upgrade(old)
    upgrade(old)  # idempotent
    assert [r.topic for r in old.referrals] == ["Regulatory pathway (FDA)"]


def test_the_demo_handoff_line_fills_a_card():
    v = campus()
    line = next(l for l in __import__("eir.seed", fromlist=["script_for"]).script_for(v.id) if l.text.startswith("Can we talk"))
    actions.mentor_message(v, ScriptedCoach(), member(v), line.text)
    r = v.open_referrals()[-1]
    assert r.topic == "Pricing + liability for stored items" and len(r.key_points) == 3 and r.question
