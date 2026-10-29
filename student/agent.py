from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SdkMcpTool,
    TextBlock,
    create_sdk_mcp_server,
    query,
)

from student.config import Config

PROMPTS_DIR = Path(__file__).parent / "prompts"

# Hard lockout: bare tool names here are removed from Claude's context entirely,
# in every permission_mode (including bypassPermissions). This is what actually
# enforces "no Bash, file-write or file-edit tools for the agent itself" -
# allowed_tools alone only auto-approves, it does not restrict.
DISALLOWED_TOOLS = [
    "Bash",
    "Read",
    "Write",
    "Edit",
    "NotebookEdit",
    "Glob",
    "Grep",
    "Task",
    "TodoWrite",
]

BUILTIN_ALLOWED_TOOLS = ["WebSearch", "WebFetch"]


@dataclass
class RunSummary:
    text: str
    turns: int
    cost_usd: float | None
    is_error: bool
    stop_reason: str | None


def _load_system_prompt(mode: str) -> str:
    system = (PROMPTS_DIR / "system.md").read_text(encoding="utf-8")
    mode_file = PROMPTS_DIR / f"{mode}.md"
    mode_text = mode_file.read_text(encoding="utf-8") if mode_file.exists() else ""
    return f"{system}\n\n---\n\n{mode_text}".strip()


def build_options(
    *,
    mode: str,
    config: Config,
    extra_tools: list[SdkMcpTool] | None = None,
) -> ClaudeAgentOptions:
    extra_tools = extra_tools or []
    mcp_servers = {}
    allowed_tools = list(BUILTIN_ALLOWED_TOOLS)

    if extra_tools:
        server = create_sdk_mcp_server(name="studenttools", version="1.0.0", tools=extra_tools)
        mcp_servers["studenttools"] = server
        allowed_tools += [f"mcp__studenttools__{t.name}" for t in extra_tools]

    return ClaudeAgentOptions(
        system_prompt={"type": "custom", "prompt": _load_system_prompt(mode)},
        mcp_servers=mcp_servers,
        allowed_tools=allowed_tools,
        disallowed_tools=DISALLOWED_TOOLS,
        permission_mode="bypassPermissions",
        max_turns=config.max_turns.get(mode, 15),
        model=config.model,
    )


async def run_agent(
    *,
    mode: str,
    prompt: str,
    config: Config,
    extra_tools: list[SdkMcpTool] | None = None,
) -> RunSummary:
    options = build_options(mode=mode, config=config, extra_tools=extra_tools)

    final_text_parts: list[str] = []
    turns = 0
    cost_usd: float | None = None
    is_error = False
    stop_reason: str | None = None

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    final_text_parts.append(block.text)
        elif isinstance(message, ResultMessage):
            turns = message.num_turns
            cost_usd = message.total_cost_usd
            is_error = message.is_error
            stop_reason = message.stop_reason

    return RunSummary(
        text="\n".join(final_text_parts),
        turns=turns,
        cost_usd=cost_usd,
        is_error=is_error,
        stop_reason=stop_reason,
    )


def log_usage_summary(summary: RunSummary) -> None:
    cost = f"${summary.cost_usd:.4f}" if summary.cost_usd is not None else "n/a"
    status = "error" if summary.is_error else "ok"
    print(f"[usage] turns={summary.turns} cost={cost} status={status}")
