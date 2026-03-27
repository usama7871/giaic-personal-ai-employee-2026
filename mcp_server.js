const { Server } = require("@modelcontextprotocol/sdk/server/index.js");
const { StdioServerTransport } = require("@modelcontextprotocol/sdk/server/stdio.js");
const { CallToolRequestSchema, ListToolsRequestSchema } = require("@modelcontextprotocol/sdk/types.js");
const nodemailer = require("nodemailer");
const twilio = require("twilio");
const fs = require("fs");
const path = require("path");
const yaml = require("js-yaml");
require("dotenv").config();

// Configuration
const VAULT_PATH = process.env.VAULT_PATH || "./AI_Employee_Vault";
const TOOLS_CONFIG_PATH = "mcp_tools.yaml";

// Initialize external services
const mailTransporter = nodemailer.createTransport({
    service: 'gmail',
    auth: {
        user: process.env.EMAIL_USER,
        pass: process.env.EMAIL_PASS
    }
});

const twilioClient = process.env.TWILIO_SID ? twilio(process.env.TWILIO_SID, process.env.TWILIO_AUTH_TOKEN) : null;

// Load tools from YAML
const loadTools = () => {
    try {
        const fileContents = fs.readFileSync(TOOLS_CONFIG_PATH, 'utf8');
        return yaml.load(fileContents).tools;
    } catch (e) {
        console.error("Failed to load tools config:", e);
        return [];
    }
};

const tools = loadTools();

// MCP Server Setup
const server = new Server(
    { name: "ai-employee-hands", version: "1.0.0" },
    { capabilities: { tools: {} } }
);

// Register Tool Listing
server.setRequestHandler(ListToolsRequestSchema, async () => {
    return {
        tools: tools.map(t => ({
            name: t.name,
            description: t.description,
            inputSchema: {
                type: "object",
                properties: Object.keys(t.parameters).reduce((acc, key) => {
                    acc[key] = { type: t.parameters[key] };
                    return acc;
                }, {})
            }
        }))
    };
});

// HITL Approval Helper
const requestApproval = (toolName, params) => {
    const approvalDir = path.join(VAULT_PATH, "Pending_Approval");
    if (!fs.existsSync(approvalDir)) fs.mkdirSync(approvalDir, { recursive: true });

    const approvalId = Date.now();
    const filePath = path.join(approvalDir, `approval_${approvalId}.md`);
    const content = `---
type: approval_request
tool: ${toolName}
id: ${approvalId}
status: pending
---
# Approval Request: ${toolName}
**Parameters:**
\`\`\`json
${JSON.stringify(params, null, 2)}
\`\`\`

## Decision
- [ ] Approve
- [ ] Deny
`;
    fs.writeFileSync(filePath, content);
    return `Action '${toolName}' queued for human approval in Pending_Approval/approval_${approvalId}.md`;
};

// Register Tool Execution
server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const { name, arguments: args } = request.params;
    const toolConfig = tools.find(t => t.name === name);

    if (!toolConfig) throw new Error(`Tool ${name} not found`);

    // Check for HITL
    if (toolConfig.requires_approval) {
        return { content: [{ type: "text", text: requestApproval(name, args) }] };
    }

    try {
        switch (name) {
            case "send_email":
                await mailTransporter.sendMail({
                    from: process.env.EMAIL_USER,
                    to: args.to,
                    subject: args.subject,
                    text: args.body
                });
                return { content: [{ type: "text", text: `Email sent to ${args.to}` }] };

            case "reply_whatsapp":
                if (!twilioClient) throw new Error("Twilio not configured");
                await twilioClient.messages.create({
                    from: `whatsapp:${process.env.TWILIO_WHATSAPP_NUMBER}`,
                    to: `whatsapp:${args.to}`,
                    body: args.message
                });
                return { content: [{ type: "text", text: `WhatsApp message sent to ${args.to}` }] };

            case "update_ticket":
                // Mock database update
                console.log(`Updating ticket ${args.ticket_id} to ${args.status}`);
                return { content: [{ type: "text", text: `Ticket ${args.ticket_id} updated to ${args.status}` }] };

            default:
                throw new Error("Tool implementation missing");
        }
    } catch (error) {
        return {
            isError: true,
            content: [{ type: "text", text: `Error: ${error.message}` }]
        };
    }
});

// Start Server
const transport = new StdioServerTransport();
server.connect(transport).then(() => {
    console.error("AI Employee Hands MCP Server running on stdio");
});

/* 
Setup Instructions:
1. npm init -y
2. npm install @modelcontextprotocol/sdk express nodemailer twilio js-yaml dotenv
3. Set up .env with EMAIL_USER, EMAIL_PASS, TWILIO_SID, TWILIO_AUTH_TOKEN, etc.
4. Run: node mcp_server.js
*/
