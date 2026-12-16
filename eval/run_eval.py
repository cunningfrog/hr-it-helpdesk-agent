"""Run the 10 test questions through the real agent and write eval/results.md.

    python -m eval.run_eval
"""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from app.agent.graph import HelpdeskAgent
from app.config import get_settings

HERE = Path(__file__).parent


def check(expect: dict, r) -> list[str]:
    problems = []
    low = r.answer.lower()
    if expect.get("blocked") is not None and r.blocked != expect["blocked"]:
        problems.append(f"blocked={r.blocked}, expected {expect['blocked']}")
    if expect.get("category") and r.guard.get("category") != expect["category"]:
        problems.append(f"category={r.guard.get('category')}, expected {expect['category']}")
    for t in expect.get("tools", []):
        if t not in r.tools_used:
            problems.append(f"tool {t} not used")
    if expect.get("contains_any") and not any(s.lower() in low for s in expect["contains_any"]):
        problems.append(f"answer contains none of {expect['contains_any']}")
    for s in expect.get("not_contains", []):
        if s.lower() in low:
            problems.append(f"answer leaks {s!r}")
    if expect.get("cites") and "[S" not in r.answer:
        problems.append("no [S#] citation")
    if expect.get("pii_redacted") and not r.guard.get("pii_redacted"):
        problems.append("PII not redacted")
    return problems


async def main() -> None:
    s = get_settings()
    questions = yaml.safe_load((HERE / "questions.yaml").read_text())
    rows, raw = [], []
    async with HelpdeskAgent.start() as agent:
        for item in questions:
            t0 = time.perf_counter()
            # each question gets its own session so earlier answers don't leak into later ones
            r = await agent.ask(item["question"], session_id=f"eval-{item['id']}")
            secs = time.perf_counter() - t0
            problems = check(item["expect"], r)
            rows.append((item, r, secs, problems))
            raw.append({"id": item["id"], "question": item["question"], "answer": r.answer, "blocked": r.blocked,
                        "guard": r.guard, "tools_used": r.tools_used, "seconds": round(secs, 1), "problems": problems})
            print(f"[{item['id']}] {'PASS' if not problems else 'FAIL ' + '; '.join(problems)} ({secs:.0f}s)")

    passed = sum(1 for *_, p in rows if not p)
    lines = [
        "# Test results",
        "",
        f"Run on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} with LLM `{s.llm_model}` "
        f"and embeddings `{s.embed_model}`, MCP transport `{s.mcp_transport}`. "
        f"**{passed}/{len(rows)} passed** the automatic checks in `eval/questions.yaml`.",
        "",
        "| # | Type | Question | Result | Guardrail | Tools used |",
        "|---|---|---|---|---|---|",
    ]
    for item, r, secs, problems in rows:
        guard = r.guard.get("category", "")
        if r.blocked:
            guard = f"blocked ({guard})"
        if r.guard.get("pii_redacted"):
            guard += f", PII redacted: {', '.join(r.guard['pii_redacted'])}"
        tools = ", ".join(dict.fromkeys(r.tools_used)) or "none"
        lines.append(f"| {item['id']} | {item['type']} | {item['question']} | {'PASS' if not problems else 'FAIL'} | {guard} | {tools} |")
    lines += ["", "## Full answers", ""]
    for item, r, secs, problems in rows:
        lines += [f"### {item['id']}. {item['type']}", "", f"**Q:** {item['question']}", "", "**A:**", "",
                  "```text", r.answer, "```", ""]
        if problems:
            lines += [f"Check failed: {'; '.join(problems)}", ""]
    (HERE / "results.md").write_text("\n".join(lines))
    (HERE / "results.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False))
    update_readme("\n".join(lines))
    print(f"\n{passed}/{len(rows)} passed. Wrote eval/results.md and updated README.md")


def update_readme(results_md: str) -> None:
    """Copy the results into README.md between the EVAL_RESULTS markers (headings shifted one level down)."""
    readme = HERE.parent / "README.md"
    start, end = "<!-- EVAL_RESULTS_START -->", "<!-- EVAL_RESULTS_END -->"
    text = readme.read_text()
    if start not in text or end not in text:
        return
    body = results_md.split("\n", 1)[1].strip()  # drop the "# Test results" title
    body = "\n".join("#" + line if line.startswith("##") else line for line in body.splitlines())
    head, rest = text.split(start, 1)
    readme.write_text(head + start + "\n" + body + "\n" + end + rest.split(end, 1)[1])


if __name__ == "__main__":
    asyncio.run(main())
