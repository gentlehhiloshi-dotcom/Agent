"""Agent HTTP API。"""

from agent.api.agent_routes import router as agent_router
from agent.api.routes import router as platform_router

__all__ = ["agent_router", "platform_router"]
