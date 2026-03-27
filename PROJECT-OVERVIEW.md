# 🤖 Project Overview: Personal AI Employee (Digital FTE)

## 🎯 Goal
An autonomous, 24/7 Digital Full-Time Employee (FTE) designed to manage communications, tasks, and memory. It acts as a proactive agent that monitors multiple channels (Gmail, WhatsApp, Web, Filesystem) and executes tasks using a local "Reasoning Loop" (powered by Gemini or Claude).

---

## 🏗 Core Architecture: "Watch -> Ingest -> Reason -> Act"

The system follows a reactive and proactive lifecycle:
1.  **Watchers**: Independent threads monitor external inputs.
2.  **Unified Ingest**: Data is normalized and pushed to a Queue (Redis or File-based).
3.  **Orchestrator**: Pops items from the queue, creates a "Ticket" in the Obsidian Vault.
4.  **Reasoning Loop**: An LLM (Gemini/Claude) analyzes the ticket, consults the `Company_Handbook.md`, and selects a tool.
5.  **MCP Tools**: The selected tool is executed via the MCP Server (e.g., `send_email`), and the ticket status is updated.

---

## 🧩 Module Breakdown

### 📡 1. Watchers (Ingestion Layer)
*   `src/gmail_watcher.py`: Monitors incoming emails using the Gmail API.
*   `src/whatsapp_watcher.py`: Monitors WhatsApp messages (via Twilio or Playwright/Browser).
*   `src/filesystem_watcher.py`: Monitors a specific directory for dropped files/documents.
*   `src/web_form.py`: A FastAPI-based lead-capture form for public inquiries.
*   `src/base_watcher.py`: Base class for all watchers, providing common queue-pushing logic.

### 🧠 2. Orchestration & Reasoning
*   `src/orchestrator.py`: The "Brain." Initializes watchers, manages the `update_queue`, creates tickets, and triggers the reasoning loop.
*   `src/engine.py`: Interfaces with LLMs (Gemini, Claude).
*   `src/ralph_loop.py`: The iterative reasoning loop that repeatedly prompts the LLM until a task is marked `<COMPLETE>`.
*   `src/unified_ingest.py`: Handles task queuing using Redis (if available) or a local file-based queue (`AI_Employee_Vault/Inbox/queue`).

### 🛠 3. Action Layer (MCP)
*   `src/mcp_server.js`: Node.js server implementing the Model Context Protocol. Acts as the AI's "hands."
*   `src/mcp_tools.yaml`: Configuration file defining available tools, their parameters, and whether they require human approval.
*   **Tools Implemented**:
    *   `send_email`: Sends emails via Nodemailer.
    *   `reply_whatsapp`: Sends messages via Twilio.
    *   `update_ticket`: Updates status in the CRM database.

### 📝 4. Memory & Transparency (Obsidian Vault)
The `AI_Employee_Vault` serves as the AI's long-term memory and workspace:
*   `Inbox/`: Raw data from watchers.
*   `Needs_Action/`: New tickets awaiting processing.
*   `In_Progress/`: Tickets currently being handled.
*   `Done/`: Completed and archived tasks.
*   `Pending_Approval/`: Actions requiring human intervention (HITL).
*   `Logs/`: Detailed reasoning logs for every decision.
*   `Briefings/`: Daily/Weekly CEO summaries.

### 📊 5. Data & Reporting
*   `src/db.py`: SQLAlchemy-based CRM database schema (`Customer`, `Ticket`, `Message`).
*   `src/briefing_generator.py`: Periodically aggregates CRM stats and accounting data to generate a "CEO Briefing" markdown file.

---

## 🔄 Key Workflows

### 🎫 Task Lifecycle
1.  **Ingest**: Watcher detects message -> `UnifiedIngest.push()`.
2.  **Creation**: `Orchestrator` pops item -> Creates `TICKET_xxx.md` in `Needs_Action`.
3.  **Reasoning**: `Orchestrator` moves ticket to `In_Progress` -> Calls `Engine` iteratively.
4.  **Action**: `Engine` calls `mcp_server` tool -> Tool executes (or queues for approval).
5.  **Resolution**: `Engine` outputs `<COMPLETE>` -> `Orchestrator` moves ticket to `Done` and updates DB.

### ⚖️ Human-in-the-Loop (HITL)
If a tool (e.g., `send_email`) has `requires_approval: true` in `mcp_tools.yaml`:
1.  `mcp_server.js` creates a markdown file in `Pending_Approval/`.
2.  The AI pauses and waits.
3.  The Human checks the `[ ] Approve` box in Obsidian.
4.  (Future implementation) A watcher detects the change and resumes the task.

---

## 💻 Tech Stack
*   **Languages**: Python 3.11+, Node.js 18+.
*   **Frameworks**: FastAPI (Web Form), SQLAlchemy (ORM).
*   **LLMs**: Google Gemini (Flash/Pro), Anthropic Claude (Opus/Sonnet).
*   **Infrastructure**: Redis (Queue), SQLite (CRM DB).
*   **Integration**: Model Context Protocol (MCP), Twilio (WhatsApp), Gmail API.
*   **Interface**: Obsidian (Markdown-based management).

---

## ⚙️ Configuration
*   `.env`: Stores API keys, database URLs, and vault paths.
*   `config.py` / `config.yaml`: Centralized configuration management.
