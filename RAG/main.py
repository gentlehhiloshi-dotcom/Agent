"""Agent 服务入口（兼容 uvicorn main:app）。"""

from agent.main import app, run

if __name__ == "__main__":
    run()
