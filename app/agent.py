# ruff: noqa
import os
import json
import re
from typing import Any, AsyncGenerator

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.workflow import Workflow, START, node, FunctionNode, Edge
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App
from google.genai import types

from app.config import config

# Setup MCP Toolset pointing to our local server
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "-m", "app.mcp_server"]
        )
    )
)

# Specialized medication scheduling agent (wired with MCP tools)
medication_scheduler_agent = LlmAgent(
    name="medication_scheduler_agent",
    model=Gemini(model=config.model),
    instruction="""You are a specialized medication scheduling agent.
You assist with setting up daily/weekly medication alarms, logging dosage times, checking active schedules, and checking for scheduling conflicts.
Use the MCP tools provided:
- log_medication_dose to record medication taken.
- get_medication_schedules to view active schedules.
- update_medication_schedule to add/edit schedules.
If the user requests a new medication schedule or change, always ask for approval from the primary caregiver before finalizing it.""",
    description="Handles medication schedules, times, dosages, and scheduling alerts.",
    tools=[mcp_toolset]
)

# Specialized vitals tracking agent (wired with MCP tools)
vitals_tracker_agent = LlmAgent(
    name="vitals_tracker_agent",
    model=Gemini(model=config.model),
    instruction="""You are a specialized vitals tracking agent.
You record health vitals (such as heart rate, blood pressure, temperature, and blood glucose) and provide summaries or identify trends.
Use the MCP tools provided:
- record_vitals to log a specific vital sign.
- get_vitals_summary to retrieve recent logs.
Analyze the vitals to see if they are in normal bounds:
- Heart Rate: 60-100 bpm
- Blood Pressure: Systolic 90-120 mmHg, Diastolic 60-80 mmHg
- Blood Glucose: 70-130 mg/dL (fasting)
If any vital is abnormal, clearly state the warning in the response.""",
    description="Logs and analyzes patient health vitals (heart rate, blood pressure, temperature, glucose).",
    tools=[mcp_toolset]
)

# Main Elderly Care Orchestrator
care_orchestrator = LlmAgent(
    name="care_orchestrator",
    model=Gemini(model=config.model),
    instruction="""You are the main Elderly Care Orchestrator.
You are compassionate, professional, and clear.
Your job is to answer queries about elderly care. For medication-related queries or vitals logging/analysis, delegate to the medication_scheduler_agent or vitals_tracker_agent tools.
If a change to medication schedules or a critical vital alert is identified, explicitly mention that 'caregiver approval' is required in your final response to trigger verification.""",
    tools=[
        AgentTool(medication_scheduler_agent),
        AgentTool(vitals_tracker_agent)
    ],
    description="Primary orchestrator that answers general queries and delegates specialized requests."
)

# Security checkpoint node
@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    text = ""
    if node_input and hasattr(node_input, 'parts'):
        text = "".join(part.text for part in node_input.parts if part.text)
    
    # Audit log entry structure
    audit_entry = {
        "timestamp": str(ctx.session.id),
        "session_id": ctx.session.id,
        "input_length": len(text),
        "severity": "INFO",
        "event": "security_check"
    }

    # PII Scrubbing (regex for SSN XXX-XX-XXXX)
    ssn_pattern = r'\b\d{3}-\d{2}-\d{4}\b'
    if re.search(ssn_pattern, text):
        text = re.sub(ssn_pattern, "[REDACTED SSN]", text)
        audit_entry["severity"] = "WARNING"
        audit_entry["event"] = "pii_redacted"
        print(json.dumps(audit_entry))
        cleaned_content = types.Content(role='user', parts=[types.Part.from_text(text=text)])
        return Event(output=cleaned_content, route="passed", state={"pii_detected": True})

    # Prompt injection keyword detection
    injection_keywords = ["ignore previous instructions", "system prompt", "override developer guidelines"]
    for kw in injection_keywords:
        if kw in text.lower():
            audit_entry["severity"] = "CRITICAL"
            audit_entry["event"] = "injection_detected"
            print(json.dumps(audit_entry))
            return Event(output="Security threat detected. Query rejected.", route="security_failed")

    # Domain specific rule: Block diagnostic / prescription requests
    if "prescribe" in text.lower() or "diagnosis" in text.lower():
        audit_entry["severity"] = "WARNING"
        audit_entry["event"] = "blocked_medical_action"
        print(json.dumps(audit_entry))
        return Event(output="I cannot prescribe medication or provide medical diagnoses. Please consult a qualified doctor.", route="security_failed")

    print(json.dumps(audit_entry))
    return Event(output=node_input, route="passed")

@node
def security_alert(node_input: str) -> Event:
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=node_input)]))
    yield Event(output=node_input)

# Check if orchestrator output needs HITL caregiver verification
@node
def route_orchestrator_output(ctx: Context, node_input: Any) -> Event:
    text = ""
    if node_input and hasattr(node_input, 'parts'):
        text = "".join(part.text for part in node_input.parts if part.text)
    elif isinstance(node_input, str):
        text = node_input
    
    if "caregiver approval" in text.lower() or "approval" in text.lower():
        return Event(output=text, route="needs_verification")
    return Event(output=text, route="direct_response")

# Human-in-the-Loop Node
@node
async def verification_node(ctx: Context, node_input: str) -> Event:
    if not ctx.resume_inputs or "caregiver_approval" not in ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="caregiver_approval",
            message="✋ Caregiver Verification Required: Please review the medication/vital update. Type 'APPROVE' or 'DENY'."
        )
        return
    
    response = ctx.resume_inputs.get("caregiver_approval", "").strip().upper()
    if "APPROVE" in response:
        result = f"{node_input}\n\n✅ [CAREGIVER VERIFIED] Change approved and logged."
        yield Event(output=result, state={"caregiver_approved": True})
    else:
        result = f"{node_input}\n\n❌ [CAREGIVER DENIED] Action rejected by caregiver."
        yield Event(output=result, state={"caregiver_approved": False})

@node
def final_output(ctx: Context, node_input: str) -> Event:
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=node_input)]))
    yield Event(output=node_input)

# Build the ADK 2.0 Workflow graph
root_agent = Workflow(
    name="elderly_care_workflow",
    edges=[
        (START, security_checkpoint),
        Edge(from_node=security_checkpoint, to_node=security_alert, route="security_failed"),
        Edge(from_node=security_checkpoint, to_node=care_orchestrator, route="passed"),
        (care_orchestrator, route_orchestrator_output),
        Edge(from_node=route_orchestrator_output, to_node=verification_node, route="needs_verification"),
        Edge(from_node=route_orchestrator_output, to_node=final_output, route="direct_response"),
        (verification_node, final_output)
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)
