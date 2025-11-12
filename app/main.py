import os
import logging
from uuid import uuid4
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from starlette_exporter import PrometheusMiddleware, handle_metrics
import asyncio

# --- Local Imports ---
from .graph import create_nephrology_graph, GraphState
from .tools import (
    PatientLookupTool,
    StructuredNephrologyFactTool,
    generate_refrag_answer,
    perform_web_search,
    preload_models
)
from .logger_config import logger




# -------------------------------------------------
#  Load Environment & App Initialization
# -------------------------------------------------
load_dotenv()

app = FastAPI(title="Nephrology REFRAG Multi-Agent System")
app.add_middleware(PrometheusMiddleware)
app.add_route("/metrics", handle_metrics)

# -------------------------------------------------
# Initialize Tools & Graph
# -------------------------------------------------
try:
    patient_lookup_instance = PatientLookupTool()
    structured_facts_instance = StructuredNephrologyFactTool()

    graph_app = create_nephrology_graph(
        patient_lookup_tool=patient_lookup_instance,
        facts_tool=structured_facts_instance,
        refrag_tool_fn=generate_refrag_answer,
        web_tool_fn=perform_web_search
    )
    logger.info(" LangGraph workflow compiled successfully.")
except Exception as e:
    logger.error(f" LangGraph compilation failed: {e}", exc_info=True)
    graph_app = None


# -------------------------------------------------
#  Request Model
# -------------------------------------------------
class ChatRequest(BaseModel):
    user_message: str
    patient_name: Optional[str] = None
    chat_history: List[List[str]] = Field(default_factory=list)
    state: Dict[str, Any] = Field(default_factory=dict)


# -------------------------------------------------
# Chat Endpoint
# -------------------------------------------------
@app.post("/chat")
async def chat(req: ChatRequest):


    if graph_app is None:
        raise HTTPException(status_code=503, detail="Agent system not initialized.")

    previous_state = req.state or {}

    initial_state = GraphState(
        user_message=req.user_message.strip(),
        patient_name=req.patient_name.strip() if req.patient_name else previous_state.get("patient_name"),
        chat_history=req.chat_history,
        discharge_report=previous_state.get("discharge_report", {}),
        tool_context=previous_state.get("tool_context", ""),
        agent_response=previous_state.get("agent_response", ""),
        messages=previous_state.get("messages", []),
        route_to=previous_state.get("route_to", "clinical"),
        clinical_tool_decision=previous_state.get("clinical_tool_decision", "refrag")
    )

    session_id = previous_state.get("session_id", str(uuid4()))

    try:
        final_state = await graph_app.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": session_id}}
        )

        agent_response = final_state.get("agent_response", "")
        route_to = final_state.get("route_to")
        tool_context_preview = final_state.get("tool_context", "")[:]

        logger.info(f"[GRAPH COMPLETED] route_to={route_to}")
        logger.info(f"[GRAPH TOOL CONTEXT PREVIEW] {tool_context_preview}")
        logger.info(f"[GRAPH AGENT RESPONSE PREVIEW] {agent_response[:]}")


        if not agent_response or agent_response.strip() == "":
            agent_response = "I could not generate a response for that question."
            final_state["agent_response"] = agent_response

        final_state["session_id"] = session_id

        logger.info(f"[RETURN TO CLIENT] {agent_response[:]}")
        return {"state": final_state}

    except Exception as e:
        logger.error(f"LangGraph execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal agent processing error: {type(e).__name__}."
        )


# -------------------------------------------------
#  Health endpoint
# -------------------------------------------------
@app.get("/health", response_class=PlainTextResponse)
def health_check():
    return "OK"


@app.on_event("startup")
async def startup_event():
    logger.info("Starting model pre-loading...")
    try:
        if preload_models():
            logger.info("Model pre-loading complete.")
        else:
            logger.warning(" Model pre-loading failed. Expect slower first response.")
    except Exception as e:
        logger.error(f" Preload failed: {e}", exc_info=True)
    logger.info("FastAPI app startup complete.")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info(" FastAPI app shutdown.")



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
