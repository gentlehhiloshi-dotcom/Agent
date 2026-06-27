"""
LangGraph Agent 工作流。

用户问题 -> Agent 判断 -> 工具调用 -> 汇总 -> 最终回答
"""

from __future__ import annotations

import logging
from typing import Annotated, Any

import agent.config.settings as settings
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langgraph.graph import END, StateGraph                                           #StateGraph，负责画图也就是制定流程图的一个类
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

from agent.agents.rag_agent import build_llm, build_system_message
from agent.core.logging_config import get_logger
from agent.tools import ALL_TOOLS

logger = get_logger("agent")


class AgentState(TypedDict):                    #负责定义全局状态中message和tools_used这两个字段的结构和更新规则，它参与的不是传入进来的message，在agent_service.py中，已经整合了Redis数据和用户提问的update_history传进来
    """Agent 图状态：消息列表 + 已用工具记录。"""          #并在_history_to_message中结合系统提示词，然后从graph.invoke()传入工作流，这个过程是没有AgentState()参与的，也就是说它参与的是工作流中整合AIMessage和ToolMessage的工作

    messages: Annotated[list[BaseMessage], add_messages]
    tools_used: list[str]


def _call_model(state: AgentState, llm_with_tools) -> dict[str, Any]:     #ChatModel类实例.invoke()传入state:message参数后会直接内部把message传给LLM并处理返回出一个AIMessage，包含两个部分，content和tool_call，如果调用，content为空或解释，tool_calls是一个列表包含了要调用的工具名和参数
    response = llm_with_tools.invoke(state["messages"])                #这里的.invoke()和下面的graph.invoke()不一样，llm_with_tools是ChatModel（在这里是ChatOpenAI）的类实例，不是LangGraph下StateGraph的类实例
    return {"messages": [response]}                                    #StateGraph和ChatOpenAI类都有.invoke()方法，前者是整条流程引擎，后者是单步推理，ChatModel类的类实例.invoke()会负责调用大模型并返回一个AIMessage，来决定是直接回答还是调用工具
                                                                       #如果不调用，则content为文本，tool_call为空    也就是说这个_call_model()才是真正根据传入message返回决策是否用工具的AIMessage的东西

def _track_tools(state: AgentState) -> dict[str, Any]:
    """从 ToolMessage 中提取工具名，合并到 tools_used。"""
    used = list(state.get("tools_used") or [])
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage):
            name = msg.name or "unknown_tool"
            if name not in used:
                used.append(name)
                logger.info("Agent 调用工具 tool=%s", name)
    return {"tools_used": used}


def build_agent_graph():                           #这个函数内部定义了一个StateGraph的类实例，并命名为graph，同时这个StateGraph的类实例在这里并不是继承自AgentState，AgentState 是状态的结构定义（图里流转的数据长什么样）：
    """构建并编译 LangGraph Agent。"""              
    llm = build_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)              #任何支持 tool calling 的 LangChain 聊天模型类（如 ChatAnthropic、ChatDeepSeek）都可以，只需调用 .bind_tools()就可以实现OpenAI Function calling功能

    def agent_node(state: AgentState) -> dict[str, Any]:
        return _call_model(state, llm_with_tools)

    graph = StateGraph(AgentState)                       ##StateGraph(AgentState) 表示：「这张图的状态按这个 TypedDict 来读写」。
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.add_node("track_tools", _track_tools)

    graph.set_entry_point("agent")                        #作用：告诉 LangGraph：“当调用 invoke() 时，从名为 'agent' 的节点开始运行”。
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})        #add_conditional_edges(from, router_function, path_map) —— 动态分岔  作用：从节点 A 执行完后，根据当前状态，动态决定去哪个节点。
    graph.add_edge("tools", "track_tools")               ##add_edge(from, to) —— 固定路线，无论什么情况，执行完节点A后永远去节点B
    graph.add_edge("track_tools", "agent")

    return graph.compile()            #当我们用StateGraph定义好流程图后必须先调用.compile()才会返回一个可执行对象，这个对象的类型是CompiledStateGraph，而你调用的 .invoke()、.stream() 等方法，实际是来自这个对象所继承的 Pregel 类。
#.compile()就是用来得到可执行的流程图的

def _history_to_messages(history: list[dict[str, str]]) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for item in history:
        role = item.get("role", "")
        content = item.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


def run_agent(                                            #run_agent()只调用build_agent_graph()、build_system_message()、_history_to_message()和graph.invoke()，其中graph.invoke()才是真正跑流程图的开关
    question: str,                                        #_call_model()、_track_tools()不是run_agent()“直接”调用的，而是graph.invoke()跑图时，按节点自动调用的
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    执行 Agent 工作流。

    Returns:
        {"answer": str, "tools_used": list[str], "messages": list[BaseMessage]}
    """
    graph = build_agent_graph()

    messages: list[BaseMessage] = [build_system_message()]                #这里负责调用get_system_prompt，get_system_prompt() 一般不单独在外部调用，而是被包进 SystemMessage 放进 messages 第一条
    if history:
        messages.extend(_history_to_messages(history))                   #这里的history是谁传进来的呢？fastapi接收请求后经过agent_routes.py调用了接口下的函数调用到了agent_service.py中的AgentService().chat
    messages.append(HumanMessage(content=question))                      #这个chat()函数会调用到run_agent并传入history，history就是在38行那被读取的，同时question是routes那调用chat()函数时传入的
                                                                         #这里的message是用来给AI的，整合了HumanMessage(用户之前说过的话)和AIMessage(AI之前说过的话)，其实就是读取了之前的redis记录后根据role拆分成HumanMessage和AIMessage再重新整合
    max_steps = getattr(settings, "AGENT_MAX_STEPS", 8)
    result = graph.invoke(                                                     #这个是被run_agent()调用，是Langgraph执行图的入口，invoke是同步的，还有两种异步的用法——graph.abatch()、graph.astream()
        {"messages": messages, "tools_used": []},                              #上面被重新整合的message最终在这里作为参数被graph.invoke()调用，然后传入给agent节点，这毕竟是流程图的执行开关
        config={"recursion_limit": max_steps * 2 + 2},
    )

    answer = ""
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
            answer = str(msg.content).strip()
            break

    tools_used = result.get("tools_used") or []
    logger.info("Agent 完成 tools=%s answer_len=%d", tools_used, len(answer))
    return {
        "answer": answer or "抱歉，暂时无法生成有效回答。",
        "tools_used": tools_used,
        "messages": result["messages"],
    }
