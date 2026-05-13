# AI Text Processing Workflow with n8n

This is my Module 21 assignment. The idea is to build a small end-to-end system where a user enters their email and some text on a frontend, the frontend sends it to a FastAPI backend, the backend sends it to an n8n workflow, and the n8n workflow uses an AI model to summarize the text, extract key points, save everything in a Google Sheet, and email the result back to the user.

I also did the bonus part. The user can paste a website URL instead of typing text. The backend scrapes the page content and sends that to the workflow instead.

## How the whole thing fits together

The user opens the Streamlit frontend in their browser and types in their email and either a block of text or a URL. They hit Submit. The frontend sends a POST request to the FastAPI backend at slash process. The backend generates a unique session id, scrapes the URL if one was provided, and then POSTs the email, text, and session id to the n8n webhook URL. The webhook node in n8n receives the data and the workflow runs the next steps automatically. First it calls Groq through an HTTP Request node to generate a 2 to 4 sentence summary. Then it calls Groq again to extract 3 key points. Then it appends a row to a Google Sheet with the session id, email, original text, summary, and key points. Finally it sends an email to the user with the summary and the key points formatted as HTML.

I picked Groq as the LLM provider instead of OpenAI because Groq has a free tier and uses the same API format as OpenAI, so the same HTTP Request node works with just a URL change.

## Project structure

```
AI_Text_Processing_n8n/
├── frontend/
│   ├── streamlit_app.py
│   └── requirements.txt
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
├── workflow.json
├── build_workflow.py
├── Ostad_n8n.mp4
├── README.md
└── demo-video-link.txt
```

## Setup

There are four things to set up. The order I followed is n8n first, then Google Sheets, then Gmail, then the backend.

### 1. Install and run n8n

The easiest way is just running it via npx. You need Node.js installed for this.

```
npx n8n
```

This downloads n8n the first time and starts the server on http://localhost:5678. Open that URL in the browser and create your local account.

### 2. Import the workflow

In the n8n dashboard, click the menu at the top right of the canvas and choose Import from File. Pick workflow.json from this repo. You should see 5 nodes show up. Webhook, AI Summary, Key Points Extraction, Google Sheets, Email Send.

### 3. Set up the Groq credential in n8n

Go to Credentials, click Create New, search for Header Auth, and fill in:

- Name: Groq API Auth
- Header Name: Authorization
- Header Value: Bearer YOUR_GROQ_API_KEY

Get a free Groq API key from console.groq.com slash keys. Then open the AI Summary and Key Points Extraction nodes one at a time and pick this credential in each one.

### 4. Set up the Google Sheets credential

Go to Credentials, click Create New, pick Google Sheets OAuth2 API. Follow the prompts to sign in with your Google account. n8n will guide you through setting up an OAuth client in Google Cloud Console if you do not already have one. The official n8n docs walk through it step by step.

Then create a new Google Sheet with the columns session_id, email, original_text, summary, key_points in the first row. Copy the sheet ID from the URL. It is the long string between slash d slash and slash edit.

Open the Google Sheets node in the workflow, paste the spreadsheet ID into the document field, and pick the credential you just created.

### 5. Set up the SMTP credential for email

Go to Credentials, click Create New, pick SMTP. If you are using Gmail, you need an App Password. Go to your Google Account security settings, turn on 2FA if it is not already on, and create an App Password for Mail.

Fill in:

- User: your-gmail@gmail.com
- Password: the App Password you just generated
- Host: smtp.gmail.com
- Port: 465
- SSL/TLS: true

Then open the Email Send node and pick this credential. Also change the From Email field at the top of the node to your Gmail address.

### 6. Activate the workflow and copy the webhook URL

In the top right of the workflow canvas, flip the Active toggle to on. Then click the Webhook node and copy the Production URL. It will look something like:

```
http://localhost:5678/webhook/ai-text-processing
```

### 7. Set up the backend

Open a terminal, go into the backend folder.

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Copy .env.example to .env and set N8N_WEBHOOK_URL to the URL you copied from n8n.

Run the backend:

```
uvicorn main:app --reload
```

It runs on http://localhost:8000.

### 8. Set up the frontend

In another terminal:

```
cd frontend
pip install -r requirements.txt
streamlit run streamlit_app.py
```

It runs on http://localhost:8501.

## How to test it

Open http://localhost:8501 in the browser. Enter your email. Enter some text or a URL. Click Submit. You should see a success message with a session id. Within a few seconds you should get an email at that address with the summary and key points, and the Google Sheet should have a new row.

## The bonus URL feature

In the frontend, switch the input type to Website URL. Paste any URL. The backend will fetch the page, strip out scripts and styles and navigation, and extract the visible text. It also truncates to 6000 characters so the AI does not get overloaded. The truncation limit can be changed via the SCRAPE_MAX_CHARS environment variable in the backend.

## Files explained

streamlit_app.py is the frontend. It has a form for email, text, and URL.

main.py is the FastAPI backend. It has one main endpoint at slash process which receives the payload, scrapes the URL if given, generates a session id, and forwards everything to n8n.

workflow.json is the exported n8n workflow with all 5 nodes and their connections.

build_workflow.py is the python script I used to generate workflow.json programmatically. The reason I did it this way is that the workflow JSON has a lot of nested structure and writing it by hand in a JSON editor is painful and error prone.

Ostad_n8n.mp4 is the recorded demo video. demo-video-link.txt just points to it.

## Notes

The session id is generated using uuid4 and truncated to 12 characters for readability. It is unique enough for this use case.

The webhook response mode is set to onReceived which means n8n returns immediately after receiving the data, instead of waiting for the whole workflow to finish. This way the backend does not block waiting for the AI calls and the sheet write. The user gets the result through the email instead.

The CORS middleware on the backend is set to allow all origins so the frontend can talk to it. In a real production system I would lock this down to specific origins but for this assignment it is fine.

## Author

Md. Shadman Sakib Rahman
