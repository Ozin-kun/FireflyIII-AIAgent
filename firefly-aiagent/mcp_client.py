"""MCP Client loader for connecting Firefly AI Agent to external/local MCP servers."""

import os
import sys
from pathlib import Path
from typing import Any

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient


def get_mcp_server_config() -> dict[str, Any]:
    """Return stdio configuration for local Excel MCP server."""
    excel_server = Path(__file__).resolve().parent / "mcp_servers" / "excel_server.py"
    cfg: dict[str, Any] = {
        "command": sys.executable,
        "args": [str(excel_server)],
        "transport": "stdio",
    }
    if os.getenv("EXCEL_MCP_DIR"):
        cfg["env"] = {"EXCEL_MCP_DIR": os.environ["EXCEL_MCP_DIR"]}
    return {"excel": cfg}


async def load_mcp_tools() -> list[BaseTool]:
    """Connect to configured MCP servers and convert their tools to LangChain BaseTools."""
    client = MultiServerMCPClient(get_mcp_server_config())
    return await client.get_tools()
