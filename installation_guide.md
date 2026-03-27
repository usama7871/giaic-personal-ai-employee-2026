# 🛠️ Installation & Local Setup Guide

Follow this guide to set up your **Personal AI Employee (Digital FTE)** locally. This system uses a "Reasoning Loop" to manage communications, tasks, and memory.

---

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

1.  **Python 3.11+**: [Download here](https://www.python.org/downloads/)
2.  **Node.js 18+**: [Download here](https://nodejs.org/)
3.  **Git**: [Download here](https://git-scm.com/)
4.  **Obsidian**: [Download here](https://obsidian.md/) (Highly recommended for visualizing the AI's "brain")
5.  **Redis (Optional)**: For high-performance task queuing. If not installed, the system will automatically fall back to a file-based queue.

---

## 🚀 Step-by-Step Installation

### 1. Clone the Repository
Open your terminal/command prompt and run:
```bash
git clone https://github.com/usama7871/giaic-hack0-personal-ai-employee.git
cd giaic-hack0-personal-ai-employee
```

### 2. Set Up Python Virtual Environment
It's best practice to use a virtual environment to manage dependencies:
```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Python Dependencies
Install all required libraries for the core engine:
```bash
pip install -r requirements.txt
```

### 4. Initialize the Project Structure
Run the setup script to generate the folder structure, initialize the SQLite database, and create your `.env` configuration file:
```bash
# Default setup (creates 'AI_Employee_Vault' folder and 'crm.db')
python src/setup_app.py
```
*Note: You can customize the path using `--path ./YourVaultName`.*

### 5. Install Node.js Dependencies (MCP Server)
The MCP (Model Context Protocol) server acts as the AI's "hands" to perform actions like sending emails.
```bash
cd src
npm install
cd ..
```

---

## ⚙️ Configuration (`.env`)

Open the `.env` file created in the root directory and fill in your API keys and credentials.

### 1. Core API Keys
-   **`GEMINI_API_KEY`**: Get one from [Google AI Studio](https://aistudio.google.com/).
-   **`CLAUDE_API_KEY`**: (Optional) If you prefer using Anthropic's Claude.

### 2. Channel Setup
-   **Gmail**:
    1.  Go to [Google Cloud Console](https://console.cloud.google.com/).
    2.  Create a project and enable the **Gmail API**.
    3.  Create "OAuth 2.0 Client IDs" and download the `credentials.json` file.
    4.  **Place `credentials.json` in the root directory** of this project.
-   **WhatsApp**:
    -   **Playwright Mode (Default)**: Uses browser automation. Ensure `WHATSAPP_MODE=playwright` is set in `.env`.
    -   **Twilio Mode**: Fill in `TWILIO_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_WHATSAPP_NUMBER`.

### 3. Email Sending (via MCP)
-   **`EMAIL_USER`**: Your Gmail address.
-   **`EMAIL_PASS`**: Your Gmail **App Password** (not your regular password). [Create one here](https://myaccount.google.com/apppasswords).

---

## 🏃 Running the System

You need to run three components in separate terminal windows:

### Window 1: The Orchestrator (The Brain)
This monitors all channels and runs the reasoning loop.
```bash
# Ensure venv is activated
python src/orchestrator.py
```

### Window 2: The MCP Server (The Hands)
This allows the AI to execute tools (send emails, etc.).
```bash
cd src
node mcp_server.js
```

### Window 3: The Web Form (The Front Desk)
Provides a public-facing lead-capture form.
```bash
# Ensure venv is activated
python src/web_form.py
```

---

## 🧠 Using the Obsidian Vault

1.  Open **Obsidian**.
2.  Click **"Open folder as vault"**.
3.  Select the `AI_Employee_Vault` folder in your project root.
4.  You can now see the AI's thoughts in real-time!
    -   **`Needs_Action/`**: New tasks.
    -   **`In_Progress/`**: Active "thinking" files.
    -   **`Pending_Approval/`**: Actions that require your "Checkmark" to proceed.

---

## ❓ Troubleshooting

-   **SQLite Errors**: Ensure no other process is locking `crm.db`.
-   **Gmail Login**: On the first run, a browser window will open for Gmail authentication. Follow the prompts.
-   **Port Conflicts**: If port `3456` or `8000` is taken, update `API_PORT` in `.env`.
-   **Windows Unicode Error**: If you see encoding errors, ensure your terminal supports UTF-8 (use PowerShell or CMD with `chcp 65001`).
