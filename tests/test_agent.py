from student.agent import DISALLOWED_TOOLS, build_options
from student.config import CareerConfig, Config, PlanConfig


def _test_config() -> Config:
    return Config(
        model="claude-sonnet-5",
        citation_style="APA7",
        timezone="Asia/Kuala_Lumpur",
        my_email="me@example.com",
        google_drive_folder_id="",
        plan=PlanConfig(default_hours_per_week=8),
        career=CareerConfig(target_field="cybersecurity", roles=[], locations=[], resume_path=""),
        max_turns={"research": 20, "study": 15, "plan": 10, "career": 25, "idea": 15, "chat": 20},
        anthropic_api_key="sk-ant-test",
    )


def test_dangerous_builtin_tools_are_hard_disallowed():
    options = build_options(mode="research", config=_test_config())
    for dangerous in ["Bash", "Read", "Write", "Edit", "NotebookEdit", "Glob", "Grep", "Task"]:
        assert dangerous in options.disallowed_tools
        assert dangerous in DISALLOWED_TOOLS


def test_allowed_tools_only_contains_websearch_webfetch_and_mcp_tools_when_no_extra_tools():
    options = build_options(mode="idea", config=_test_config())
    assert set(options.allowed_tools) == {"WebSearch", "WebFetch"}
    assert options.mcp_servers == {}


def test_extra_tool_is_namespaced_under_studenttools_and_added_to_allowed_tools():
    from claude_agent_sdk import tool

    @tool("dummy", "a dummy tool", {})
    async def dummy(args):
        return {"content": []}

    options = build_options(mode="research", config=_test_config(), extra_tools=[dummy])
    assert "mcp__studenttools__dummy" in options.allowed_tools
    assert "studenttools" in options.mcp_servers


def test_max_turns_comes_from_config_per_mode():
    config = _test_config()
    config.max_turns["plan"] = 7
    options = build_options(mode="plan", config=config)
    assert options.max_turns == 7


def test_permission_mode_is_bypass_so_headless_runs_never_hang_on_a_prompt():
    options = build_options(mode="research", config=_test_config())
    assert options.permission_mode == "bypassPermissions"
