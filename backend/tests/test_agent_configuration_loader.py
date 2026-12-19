
import json

import pytest

from app.registry import configuration_loader as loader


@pytest.fixture
def agent_files(tmp_path, monkeypatch):
    agent_dir = tmp_path / "config" / "agents" / "AG001"
    agent_dir.mkdir(parents=True)

    config_path = agent_dir / "config.json"
    instructions_path = agent_dir / "system-instructions.md"

    governance = {
        "status": "disabled",
        "implementation_status": "specification_only",
        "autonomy": "recommendation_only",
        "execution_enabled": False,
        "activation_allowed": False,
        "approval_required": True,
        "external_publishing": False,
        "tools_enabled": [],
    }

    agent = {
        "id": "AG001",
        "name": "Chief Marketing Officer Agent",
        "department": "Management & Strategy",
        "version": "0.1.0",
        "configuration_path": "config/agents/AG001/config.json",
        "system_instructions_path": (
            "config/agents/AG001/system-instructions.md"
        ),
        **governance,
    }

    config_path.write_text(
        json.dumps({
            "agent_id": "AG001",
            "name": agent["name"],
            "governance": governance,
        }),
        encoding="utf-8",
    )
    instructions_path.write_text(
        "Act as a strategic marketing advisor.",
        encoding="utf-8",
    )

    monkeypatch.setattr(loader, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(loader, "_find_agent", lambda agent_id: agent)

    return agent


def test_loads_valid_agent_configuration(agent_files):
    result = loader.load_agent_configuration("AG001")

    assert result["agent"]["id"] == "AG001"
    assert result["configuration"]["agent_id"] == "AG001"
    assert "strategic marketing advisor" in result["system_instructions"]
    assert result["execution_allowed"] is False


def test_rejects_configuration_path_outside_project(
    agent_files, monkeypatch
):
    agent_files["configuration_path"] = "../../outside.json"

    with pytest.raises(loader.AgentConfigurationError):
        loader.load_agent_configuration("AG001")


def test_rejects_governance_mismatch(agent_files, tmp_path):
    config_path = tmp_path / agent_files["configuration_path"]
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["governance"]["execution_enabled"] = True
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(loader.AgentConfigurationError, match="execution_enabled"):
        loader.load_agent_configuration("AG001")


def test_rejects_wrong_agent_id(agent_files, tmp_path):
    config_path = tmp_path / agent_files["configuration_path"]
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["agent_id"] = "AG002"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(loader.AgentConfigurationError, match="agent_id"):
        loader.load_agent_configuration("AG001")


def test_rejects_empty_system_instructions(agent_files, tmp_path):
    instructions_path = tmp_path / agent_files["system_instructions_path"]
    instructions_path.write_text("", encoding="utf-8")

    with pytest.raises(loader.AgentConfigurationError, match="empty"):
        loader.load_agent_configuration("AG001")
