# Submission Write-Up: Elderly Care Assistant

## Problem Statement

As the global population ages, millions of elderly individuals live independently while managing multiple prescription medications and tracking dynamic health vitals (such as blood pressure, heart rate, and blood sugar). Mismanaging medications or failing to spot vital trends leads to significant health risks and hospitalization. Caregivers and family members want to monitor health status without compromising independence. There is a critical need for an automated, secure, and compassionate digital assistant that schedules care, tracks health parameters, and integrates human caregivers when safety-critical decisions are needed.

## Solution Architecture

The system coordinates between a primary coordinator agent, multiple sub-agents, local database tools via an MCP Server, and security/HITL verification gates:

```mermaid
graph TD
  START[START] --> SC[Security Checkpoint]
  SC -- passed --> CO[Care Orchestrator Agent]
  SC -- security_failed --> SA[Security Alert Node]
  CO -- delegates to --> MSA[Medication Scheduler Sub-Agent]
  CO -- delegates to --> VTA[Vitals Tracker Sub-Agent]
  CO --> ROO[Route Orchestrator Output]
  ROO -- needs_verification --> VN[Verification Node / HITL caregiver_approval]
  ROO -- direct_response --> FO[Final Output]
  VN -- unconditional --> FO
  MSA -- uses tools --> MCP[MCP Server Tools]
  VTA -- uses tools --> MCP
```

## Concepts Used

This project makes use of the following features of the Google Agent Development Kit (ADK) and related tools:

1. **ADK Workflow Graph API (ADK 2.0):** Defined in [agent.py](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L143-L157), coordinates the flow between inputs, security checkpoints, LLM agents, and conditional/unconditional routes.
2. **LlmAgent Nodes:** Used to define the sub-agents (`medication_scheduler_agent` at [agent.py:L26](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L26) and `vitals_tracker_agent` at [agent.py:L40](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L40)) and the main orchestrator (`care_orchestrator` at [agent.py:L57](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L57)).
3. **AgentTool:** Enables the primary `care_orchestrator` to delegate tasks to the specialized sub-agents ([agent.py:L67-L70](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L67-L70)).
4. **MCP Server:** Implemented in [mcp_server.py](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/mcp_server.py) using the FastMCP framework to provide standardized tools for database access.
5. **Security Checkpoint Node:** Configured at [agent.py:L74-L113](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L74-L113) to sanitize inputs, prevent injection, and log security audits.
6. **Agents CLI:** Scaffolding, installation, local testing (`make playground`), and evaluation integrations.

## Security Design

The security system contains multiple controls configured inside the `security_checkpoint` workflow node:
* **PII Scrubbing:** Automatically scrubs Social Security Numbers (SSN) to protect identity.
* **Prompt Injection Detection:** Filters input against keywords like `"ignore previous instructions"` or `"override developer guidelines"` to block attempts to hijack the model.
* **Domain-Specific Medical Rules:** Prevents the agent from performing diagnostic or prescription functions. It rejects queries containing medical diagnoses or prescriptions and routes them to `security_alert`.
* **Structured Audit Logging:** Every query outputs a JSON log containing metadata (severity, event type, input length, timestamp) for security monitoring.

## MCP Server Design

The local Model Context Protocol (MCP) server exposes the following 5 tools to let agents interact with data safely:
1. `log_medication_dose` — Saves details (medication, dose, time taken) about a patient taking their medication.
2. `get_medication_schedules` — Retrieves active medication schedules and times.
3. `update_medication_schedule` — Safely adds or updates medication schedules (dose, time, frequency).
4. `record_vitals` — Logs numerical readings (value, unit) for vital signs.
5. `get_vitals_summary` — Retrieves all logged vital statistics.

## Human-in-the-Loop (HITL) Flow

A human-in-the-loop verification gate is wired into the workflow at `verification_node` ([agent.py:L129-L141](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/app/agent.py#L129-L141)). 
* **Why it matters:** Changing medication routines is a safety-critical activity. The orchestrator is programmed to identify when a user makes a scheduling change, triggering an approval request instead of executing it directly.
* **Mechanism:** The workflow yields a `RequestInput` with the interrupt ID `"caregiver_approval"`. The execution is paused until a caregiver inputs `APPROVE` or `DENY`, which then updates the state and logs the outcome.

## Demo Walkthrough

The project is verified using the following scenarios:
1. **Scenario 1:** The user requests active schedules. The orchestrator delegates to the scheduling agent, which executes the MCP tool and summarizes the active medications.
2. **Scenario 2:** The user attempts to add a new medication. The orchestrator detects this and pauses for approval. The caregiver submits `APPROVE` which resumes the workflow and commits the change.
3. **Scenario 3:** The user logs a heart rate of 105 bpm. The vitals tracker agent detects that 105 bpm exceeds the 100 bpm limit, logs the reading, and appends a warning.

## Impact & Value Statement

The Elderly Care Assistant provides peace of mind to families and caregivers while supporting independent living for seniors. By combining automated schedule tracking, proactive health warnings, prompt/PII guardrails, and caregiver approval overrides, it strikes a perfect balance between speed, utility, and absolute safety.
