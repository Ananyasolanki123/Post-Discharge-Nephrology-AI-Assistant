import logging
import json
from typing import TypedDict, Literal, Dict, Any, List
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from .agent import (
    receptionist_agent_logic,
    clinical_tool_router_logic,
    clinical_tool_executor,
    clinical_agent_synthesis_logic
)

# Initialize logger
from .logger_config import logger
logger.info("LangGraph setup module loaded.")

# ---------------------------------------------------------
# Graph State
# ---------------------------------------------------------
class GraphState(TypedDict):
    user_message: str
    patient_name: str
    discharge_report: Dict[str, Any]
    tool_context: str
    agent_response: str
    chat_history: List[List[str]]
    messages: List[Any]
    route_to: Literal["clinical", "reception", "end", "wait_for_name"]
    clinical_tool_decision: Literal["facts", "nephrology", "refrag", "web"]

#----------------------------------------------------------
#  Receptionist logic wrapper
#---------------------------------------------------------

def execute_receptionist(state: GraphState, patient_lookup_tool) -> GraphState:
    return receptionist_agent_logic(state, patient_lookup_tool)

#----------------------------------------------------------
#  Clinicial agent router logic wrapper
#---------------------------------------------------------
def clinical_router(state: GraphState) -> GraphState:
    return clinical_tool_router_logic(state)

#----------------------------------------------------------
#  Clinical tool executer logic wrapper
#---------------------------------------------------------
def execute_tool(state: GraphState, refrag_tool, facts_tool, web_tool) -> GraphState:
    return clinical_tool_executor(state, refrag_tool=refrag_tool, facts_tool=facts_tool, web_tool=web_tool)

#----------------------------------------------------------
#  Clinical agent logic wrapper
#---------------------------------------------------------
def synthesis_node(state: GraphState) -> GraphState:
    return clinical_agent_synthesis_logic(state)

# ---------------------------------------------------------
#  LangGraph Workflow
# ---------------------------------------------------------
def create_nephrology_graph(patient_lookup_tool, facts_tool, refrag_tool_fn, web_tool_fn):
    workflow = StateGraph(GraphState)

    workflow.add_node("receptionist", lambda s: execute_receptionist(s, patient_lookup_tool))
    workflow.add_node("router", clinical_router)

    workflow.add_node("executor", lambda s: execute_tool(s, refrag_tool=refrag_tool_fn, facts_tool=facts_tool, web_tool=web_tool_fn))

    workflow.add_node("synthesis", synthesis_node)

    workflow.set_entry_point("receptionist")

    workflow.add_conditional_edges(
        "receptionist",
        lambda s: s["route_to"],
        {
            "clinical": "router",
            "end": END,
            "wait_for_name": END
        }
    )

    workflow.add_conditional_edges(
        "router",
        lambda s: s["clinical_tool_decision"],
        {"facts": "executor", "refrag": "executor", "web": "executor"}
    )

    workflow.add_edge("executor", "synthesis")
    workflow.add_edge("synthesis", END)

    compiled_graph = workflow.compile(checkpointer=MemorySaver())
    logger.info("LangGraph nephrology workflow compiled successfully with synthesis enabled.")
    return compiled_graph
