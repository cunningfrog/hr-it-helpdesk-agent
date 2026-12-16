"""Terminal chat:  python -m app.cli   (or: python -m app.cli "How many leave days does E102 have left?")"""

from __future__ import annotations

import asyncio
import sys

from app.agent.graph import HelpdeskAgent


async def main() -> None:
    async with HelpdeskAgent.start() as agent:
        if len(sys.argv) > 1:
            result = await agent.ask(" ".join(sys.argv[1:]))
            print(result.answer)
            print(f"\n[guard: {result.guard}] [tools: {result.tools_used}]")
            return
        print("Northwind Labs HR & IT helpdesk. Type 'exit' to quit.")
        while True:
            try:
                q = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if q.lower() in {"exit", "quit"}:
                break
            result = await agent.ask(q, session_id="cli")
            print(f"\nAssistant: {result.answer}")


if __name__ == "__main__":
    asyncio.run(main())
