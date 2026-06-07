"""LoopChecker — custom BaseAgent that increments the iteration counter and
checks whether the ReviewerAgent has approved the code.  If approved it
raises an escalation event so the LoopAgent terminates cleanly.
"""

from __future__ import annotations

from typing import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions


class LoopCheckerAgent(BaseAgent):
    """Reads 'review_approved' from session state and escalates if True."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        iteration: int = ctx.session.state.get("iteration_count", 0) + 1
        ctx.session.state["iteration_count"] = iteration

        approved: bool = ctx.session.state.get("review_approved", False)

        print(
            f"  [LoopChecker] iteration={iteration}, approved={approved}"
        )

        yield Event(
            author=self.name,
            actions=EventActions(escalate=approved),
        )
