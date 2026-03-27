# 🤖 Personal AI Employee (Digital FTE)

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Framework-green.svg)](https://fastapi.tiangolo.com/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-orange.svg)](https://modelcontextprotocol.io/)
[![Obsidian](https://img.shields.io/badge/Obsidian-Memory-purple.svg)](https://obsidian.md/)

An autonomous, 24/7 Digital Full-Time Employee (FTE) designed to manage communications, tasks, and memory. Built for the GIAIC Hackathon, this system acts as a proactive agent that monitors multiple channels and executes tasks using a local "Reasoning Loop."

---

## 📖 Table of Contents
1. [Prerequisites](#-prerequisites)
2. [Detailed Setup Instructions](#-detailed-setup-instructions)
3. [Architecture Overview](#-architecture-overview)
4. [Component Breakdown](#-component-breakdown)
5. [The Obsidian Brain](#-the-obsidian-brain)
6. [Human-in-the-Loop (HITL)](#-human-in-the-loop-hitl)
7. [Troubleshooting](#-troubleshooting)
8. [License](#-license)

---

## 🛠 Prerequisites

Before starting, ensure you have the following installed on your machine:
- **Python 3.11+**: The core logic engine.
- **Node.js 18+**: Required for the MCP Server tools.
- **Redis (Optional)**: For high-performance task queuing. Falls back to file-based queue if unavailable.
- **Obsidian**: For visualizing the AI's "brain" and long-term memory.
- **Git**: For version control.

---

## 🚀 Detailed Setup Instructions

### 1. Clone the Repository
```bash
git clone https://github.com/usama7871/giaic-hack0-personal-ai-employee.git
cd giaic-hack0-personal-ai-employee
```

### 2. Install Python Dependencies
It is recommended to use a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Initialize the Project Environment
Run the setup script to generate the folder structure, initialize the SQLite database, and create your `.env` configuration file:
```bash
python src/setup_app.py --path ./AI_Employee_Vault --db sqlite:///crm.db
```

### 4. Configure Your Environment (`.env`)
Open the generated `.env` file and configure the following sections:

#### **LLM Configuration**
- `GEMINI_API_KEY`: Get one from [Google AI Studio](https://aistudio.google.com/).
- `CLAUDE_API_KEY`: (Optional) If using Anthropic's Claude.

#### **Channel Integration**
- **Gmail**: 
  1. Go to [Google Cloud Console](https://console.cloud.google.com/).
  2. Create a project, enable Gmail API.
  3. Download `credentials.json` and place it in the root directory.
- **WhatsApp**: 
  - Fill `TWILIO_SID` and `TWILIO_AUTH_TOKEN` for Twilio WhatsApp API.
  - Or set `WHATSAPP_MODE=playwright` for browser-based automation.

#### **System Paths**
- `VAULT_PATH`: Absolute path to your Obsidian vault.
- `DB_URL`: Database connection string (default: `sqlite:///crm.db`).

### 5. Initialize the MCP Server (Node.js)
The MCP server provides the "hands" for the AI (tools to send emails, etc.).
```bash
cd src
npm init -y
npm install @modelcontextprotocol/sdk nodemailer twilio js-yaml dotenv
```

### 6. Running the System
You need to run multiple components for the full experience:

- **Orchestrator (The Brain)**: Monitors all channels and runs the reasoning loop.
  ```bash
  python src/orchestrator.py
  ```
- **Web Form (The Front Desk)**: Provides a public-facing contact form.
  ```bash
  python src/web_form.py
  ```
- **MCP Server (The Hands)**: Allows the LLM to take actions.
  ```bash
  node src/mcp_server.js
  ```

---

## 🏗 Architecture Overview

The system follows a **Watch -> Ingest -> Reason -> Act** lifecycle:

1. **Watchers**: Independent threads (Gmail, WhatsApp, Filesystem, Web) monitor external inputs.
2. **Unified Ingest**: Data is normalized and pushed to a Queue (Redis or File-based).
3. **Orchestrator**: Pops items from the queue, creates a "Ticket" in the Obsidian Vault.
4. **Reasoning Loop**: An LLM (Gemini/Claude) analyzes the ticket, consults the `Company_Handbook.md`, and selects a tool.
5. **MCP Tools**: The selected tool is executed (e.g., `send_email`), and the ticket status is updated.

---

## 📁 Component Breakdown

| File | Purpose |
| :--- | :--- |
| `src/orchestrator.py` | Main loop that handles task assignment and reasoning iterations. |
| `src/setup_app.py` | Scaffolding script for first-time setup and vault initialization. |
| `src/mcp_server.js` | Implementation of the Model Context Protocol for tool execution. |
| `src/db.py` | Database schema for CRM, customers, and message history. |
| `src/web_form.py` | A FastAPI application providing a simple lead-capture form. |
| `src/briefing_generator.py` | Generates summaries of AI activities for human review. |

---

## 🧠 The Obsidian Brain

The `AI_Employee_Vault` is where the AI lives. It is designed to be fully transparent:
- **Inbox**: Raw incoming data files.
- **Needs_Action**: New tasks that the AI hasn't started yet.
- **In_Progress**: Tasks currently being "thought about."
- **Done**: Completed tasks and archived tickets.
- **Logs**: Detailed execution logs for every decision made.
- **Plans**: Strategic documents the AI creates before multi-step actions.

---

## ⚖️ Human-in-the-Loop (HITL)

Safety is a priority. Certain tools in `src/mcp_tools.yaml` are marked with `requires_approval: true`.
When the AI wants to use these tools (e.g., sending an invoice > PKR 50,000):
1. The action is paused.
2. A markdown file is generated in `Pending_Approval/`.
3. The AI waits until a human checks the `[ ] Approve` box in Obsidian.

---

## ❓ Troubleshooting

**Q: UnicodeEncodeError on Windows during setup?**
A: Ensure you are using the latest `setup_app.py` which includes `encoding='utf-8'` in all `write_text` calls.

**Q: Redis connection failed?**
A: Don't worry. The system automatically switches to a local filesystem queue in `AI_Employee_Vault/Inbox/queue`.

**Q: MCP Server won't start?**
A: Make sure you ran `npm install` inside the `src` directory and have a valid `.env` file in the root.

**Q: Gmail API not working?**
A: Ensure `credentials.json` is present and you've authorized the app on the first run (it will open a browser window).

---

## 📜 License
MIT License. Created with ❤️ for the GIAIC Hackathon 0.
