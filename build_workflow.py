"""
Generates the n8n workflow JSON file.

The workflow has 5 nodes:
  Webhook -> AI Summary -> Key Points Extraction -> Google Sheets -> Email Send

It uses Groq as the LLM provider via HTTP Request nodes (Groq is OpenAI-compatible).
"""

import json
import uuid


def nid():
    return str(uuid.uuid4())


# Pre-generate node IDs so we can reference them in connections
WEBHOOK_ID = nid()
SUMMARY_ID = nid()
KEY_POINTS_ID = nid()
SHEETS_ID = nid()
EMAIL_ID = nid()


summary_body = (
    "={\n"
    '  "model": "llama-3.3-70b-versatile",\n'
    '  "messages": [\n'
    "    {\n"
    '      "role": "system",\n'
    '      "content": "You are a concise summarizer. Given a piece of text, write a clear summary in 2 to 4 sentences. Output only the summary text. No preamble, no markdown, no bullet points."\n'
    "    },\n"
    "    {\n"
    '      "role": "user",\n'
    "      \"content\": {{ JSON.stringify($('Webhook').item.json.body.text) }}\n"
    "    }\n"
    "  ],\n"
    '  "temperature": 0.3,\n'
    '  "max_tokens": 400\n'
    "}"
)

key_points_body = (
    "={\n"
    '  "model": "llama-3.3-70b-versatile",\n'
    '  "messages": [\n'
    "    {\n"
    '      "role": "system",\n'
    '      "content": "Extract exactly 3 key points from the given text. Output them as a numbered list, one point per line, like:\\n1. ...\\n2. ...\\n3. ...\\nNo preamble. No extra commentary."\n'
    "    },\n"
    "    {\n"
    '      "role": "user",\n'
    "      \"content\": {{ JSON.stringify($('Webhook').item.json.body.text) }}\n"
    "    }\n"
    "  ],\n"
    '  "temperature": 0.3,\n'
    '  "max_tokens": 400\n'
    "}"
)


nodes = [
    {
        "parameters": {
            "httpMethod": "POST",
            "path": "ai-text-processing",
            "responseMode": "onReceived",
            "options": {},
        },
        "id": WEBHOOK_ID,
        "name": "Webhook",
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 2,
        "position": [-1200, 300],
        "webhookId": "ai-text-processing",
    },
    {
        "parameters": {
            "method": "POST",
            "url": "https://api.groq.com/openai/v1/chat/completions",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendHeaders": True,
            "headerParameters": {
                "parameters": [
                    {"name": "Content-Type", "value": "application/json"}
                ]
            },
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": summary_body,
            "options": {},
        },
        "id": SUMMARY_ID,
        "name": "AI Summary",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [-950, 300],
        "credentials": {
            "httpHeaderAuth": {
                "id": "groq-credential",
                "name": "Groq API Auth",
            }
        },
    },
    {
        "parameters": {
            "method": "POST",
            "url": "https://api.groq.com/openai/v1/chat/completions",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendHeaders": True,
            "headerParameters": {
                "parameters": [
                    {"name": "Content-Type", "value": "application/json"}
                ]
            },
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": key_points_body,
            "options": {},
        },
        "id": KEY_POINTS_ID,
        "name": "Key Points Extraction",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [-700, 300],
        "credentials": {
            "httpHeaderAuth": {
                "id": "groq-credential",
                "name": "Groq API Auth",
            }
        },
    },
    {
        "parameters": {
            "operation": "append",
            "documentId": {
                "__rl": True,
                "value": "REPLACE_WITH_YOUR_SPREADSHEET_ID",
                "mode": "id",
            },
            "sheetName": {
                "__rl": True,
                "value": "Sheet1",
                "mode": "name",
            },
            "columns": {
                "mappingMode": "defineBelow",
                "value": {
                    "session_id": "={{ $('Webhook').item.json.body.session_id }}",
                    "email": "={{ $('Webhook').item.json.body.email }}",
                    "original_text": "={{ $('Webhook').item.json.body.text }}",
                    "summary": "={{ $('AI Summary').item.json.choices[0].message.content }}",
                    "key_points": "={{ $('Key Points Extraction').item.json.choices[0].message.content }}",
                },
                "matchingColumns": [],
                "schema": [
                    {"id": "session_id", "displayName": "session_id", "required": False, "defaultMatch": False, "display": True, "type": "string", "canBeUsedToMatch": True},
                    {"id": "email", "displayName": "email", "required": False, "defaultMatch": False, "display": True, "type": "string", "canBeUsedToMatch": True},
                    {"id": "original_text", "displayName": "original_text", "required": False, "defaultMatch": False, "display": True, "type": "string", "canBeUsedToMatch": True},
                    {"id": "summary", "displayName": "summary", "required": False, "defaultMatch": False, "display": True, "type": "string", "canBeUsedToMatch": True},
                    {"id": "key_points", "displayName": "key_points", "required": False, "defaultMatch": False, "display": True, "type": "string", "canBeUsedToMatch": True},
                ],
            },
            "options": {},
        },
        "id": SHEETS_ID,
        "name": "Google Sheets",
        "type": "n8n-nodes-base.googleSheets",
        "typeVersion": 4.5,
        "position": [-450, 300],
        "credentials": {
            "googleSheetsOAuth2Api": {
                "id": "google-sheets-credential",
                "name": "Google Sheets account",
            }
        },
    },
    {
        "parameters": {
            "fromEmail": "your-gmail@gmail.com",
            "toEmail": "={{ $('Webhook').item.json.body.email }}",
            "subject": "=Your AI Text Processing Result (Session {{ $('Webhook').item.json.body.session_id }})",
            "emailFormat": "html",
            "html": (
                "=<html><body style=\"font-family: Arial, sans-serif; line-height: 1.5;\">"
                "<h2>Your AI Text Processing Result</h2>"
                "<p><strong>Session ID:</strong> {{ $('Webhook').item.json.body.session_id }}</p>"
                "<h3>Summary</h3>"
                "<p>{{ $('AI Summary').item.json.choices[0].message.content }}</p>"
                "<h3>Key Points</h3>"
                "<pre style=\"white-space: pre-wrap; font-family: Arial, sans-serif;\">{{ $('Key Points Extraction').item.json.choices[0].message.content }}</pre>"
                "<hr>"
                "<p style=\"color: #888; font-size: 12px;\">Sent automatically by the AI Text Processing Workflow built in n8n.</p>"
                "</body></html>"
            ),
            "options": {},
        },
        "id": EMAIL_ID,
        "name": "Email Send",
        "type": "n8n-nodes-base.emailSend",
        "typeVersion": 2.1,
        "position": [-200, 300],
        "credentials": {
            "smtp": {
                "id": "smtp-credential",
                "name": "SMTP account",
            }
        },
    },
]


connections = {
    "Webhook": {
        "main": [[{"node": "AI Summary", "type": "main", "index": 0}]]
    },
    "AI Summary": {
        "main": [[{"node": "Key Points Extraction", "type": "main", "index": 0}]]
    },
    "Key Points Extraction": {
        "main": [[{"node": "Google Sheets", "type": "main", "index": 0}]]
    },
    "Google Sheets": {
        "main": [[{"node": "Email Send", "type": "main", "index": 0}]]
    },
}


workflow = {
    "name": "AI Text Processing Workflow",
    "nodes": nodes,
    "connections": connections,
    "active": False,
    "settings": {"executionOrder": "v1"},
    "versionId": str(uuid.uuid4()),
    "id": str(uuid.uuid4()),
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}


with open("workflow.json", "w", encoding="utf-8") as f:
    json.dump(workflow, f, indent=2, ensure_ascii=False)


print("workflow.json written.")
print(f"Nodes: {len(nodes)}")
print(f"Connections: {len(connections)}")
