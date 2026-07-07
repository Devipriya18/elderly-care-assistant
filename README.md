# Elderly Care Assistant

A compassionate, secure, and intelligent personal concierge assistant that coordinates medication schedules, logs health vitals, and schedules wellness check-ins for the elderly, featuring caregiver verification gates.

## Prerequisites

Ensure you have the following installed on your machine:
* Python 3.11 or higher
* [uv](https://docs.astral.sh/uv/) — Python package manager
* A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

1. Clone the repository:
   ```bash
   git clone <repo-url>
   cd elderly-care-assistant
   ```

2. Configure environment variables:
   ```bash
   cp .env.example .env   # Add your GOOGLE_API_KEY inside the .env file
   ```

3. Install dependencies:
   ```bash
   make install
   ```

4. Launch the interactive playground:
   ```bash
   make playground        # Opens the Dev UI at http://localhost:18081
   ```

## Architecture Diagram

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

## How to Run

* **Interactive Playground:** Run `make playground` to launch the web interface at `http://localhost:18081`.
* **FastAPI Server:** Run `make run` to spin up a local FastAPI server (ambient mode) on port `8000`.

## Sample Test Cases

### Test Case 1: Check Active Medication Schedules
* **Input:** `"What are the scheduled medications for today?"`
* **Expected:** The Orchestrator delegates the request to the `medication_scheduler_agent`, which calls the `get_medication_schedules` MCP tool to retrieve the active schedules (e.g. Aspirin 81mg, Metformin 500mg).
* **Check:** The response displays a list of active medications and dosages in the Playground UI.

### Test Case 2: Medication Change with Caregiver Verification
* **Input:** `"Please add a medication: 50mg Lisinopril daily at 8:00 AM."`
* **Expected:** The Orchestrator routes the request to the `medication_scheduler_agent`. Since this is a new schedule change, the system triggers the Human-in-the-Loop caregiver approval step.
* **Check:** The Playground UI pauses and displays the approval prompt: `✋ Caregiver Verification Required: Please review the medication/vital update. Type 'APPROVE' or 'DENY'.`

### Test Case 3: Log and Analyze Health Vitals
* **Input:** `"Log a heart rate reading of 105 bpm."`
* **Expected:** The Orchestrator routes the request to `vitals_tracker_agent` which saves it using the `record_vitals` MCP tool. It analyzes the value and flags that 105 bpm is above the normal range (60-100 bpm).
* **Check:** The response confirms logging and adds a warning: *warning: heart rate is elevated (above 100 bpm)*.

## Troubleshooting

1. **Error: API key 404/Retired Model**
   * *Cause:* Old model `gemini-1.5-*` is set or the API key is invalid/missing.
   * *Fix:* Ensure `.env` is updated with a valid key and `GEMINI_MODEL` is set to `gemini-2.5-flash`.
2. **Error: "no agents found" or "extra arguments" on Windows**
   * *Cause:* PowerShell wildcards expansion.
   * *Fix:* Run the explicit command directly: `uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents`.
3. **Changes to code not reflecting in playground**
   * *Cause:* Hot-reload conflicts with subprocesses/MCP on Windows.
   * *Fix:* Run the port killer command and restart:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     ```

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: elderly-care-assistant
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   cd elderly-care-assistant
   git init
   git add .
   git commit -m "Initial commit: elderly-care-assistant ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/elderly-care-assistant.git
   git push -u origin main

3. Verify .gitignore includes:
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/

⚠ NEVER push .env to GitHub. Your API key will be exposed publicly.

## Assets

* **Architecture Diagram:** ![Workflow Diagram](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/assets/architecture_diagram.png)
* **Cover Banner:** ![Cover Banner](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/assets/cover_page_banner.png)

## Demo Script

The narration guide is available at [DEMO_SCRIPT.txt](file:///c:/Users/devi%20priya/OneDrive/Documents/adk-workspace/elderly-care-assistant/DEMO_SCRIPT.txt).
