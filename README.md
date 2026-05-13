# AI Text Processing Workflow with n8n

This is my Module 21 assignment.

## What it is

A small web app that takes some text from the user and gives them back a summary and 3 key points, both by email and saved in a Google Sheet. The whole thing is glued together with n8n so I do not have to write a long backend that does all the AI calls and the Sheet writes and the SMTP myself. n8n handles all that as a visual workflow.

There is a frontend (Streamlit) for the user to type in, a backend (FastAPI) that does some preparation work and forwards the request, and then n8n that does the actual heavy lifting.

## What it does

The user opens the page, types their email address, pastes in some text (or a website URL for the bonus version), and clicks Submit. A few seconds later two things happen.

One, the user gets an email in their inbox with a short summary of the text in 2 to 4 sentences and 3 key points as a numbered list.

Two, a new row appears in a Google Sheet with the session id, the email address, the original text, the summary, and the key points. So there is a permanent log of every request.

If the user picked the URL mode instead of pasting text, the backend fetches that webpage first, strips out the HTML noise like navigation and scripts, and feeds the cleaned text into the same pipeline. So the user can effectively get a summary of any article on the internet just by giving the link.

## How it does it

There are 3 parts that talk to each other.

**Streamlit frontend.** Just a form. Email box, a radio toggle for text or URL, an input field, and a submit button. When the user submits, the frontend packages the inputs into a JSON payload and POSTs it to the backend at `/process`.

**FastAPI backend.** It has one endpoint, `/process`. It validates the email, scrapes the URL if one was given (using requests plus BeautifulSoup to extract clean text from the HTML and truncate it to 6000 characters so the LLM does not choke), generates a unique session id with uuid4, and then forwards everything to the n8n webhook URL. The reason the backend exists at all is to keep the frontend dumb and handle the scraping in Python instead of trying to do it inside n8n.

**n8n workflow.** This is where the chain happens. The workflow has 5 nodes wired in a line:

1. **Webhook** - listens for the POST from the backend.
2. **AI Summary** (HTTP Request) - sends the text to Groq's chat completions API with a prompt asking for a 2 to 4 sentence summary.
3. **Key Points Extraction** (HTTP Request) - sends the same text to Groq again with a different prompt asking for exactly 3 key points in a numbered list.
4. **Google Sheets** - appends a row to the spreadsheet with session_id, email, original_text, summary, key_points. Uses OAuth2 to authenticate.
5. **Email Send** - sends an HTML email to the user's address through Gmail SMTP (using an App Password). The email shows the session id, the summary, and the key points.

Each node reads from the earlier nodes using n8n expressions like `{{ $('AI Summary').item.json.choices[0].message.content }}` to pull out the relevant data.

I picked Groq as the LLM because they have a free tier and use the same OpenAI-compatible API format, which means the same HTTP Request node works with just a URL change. The model I used is `llama-3.3-70b-versatile`.

The webhook response mode is set to onReceived which means n8n returns immediately after getting the data, instead of making the backend wait for the whole workflow to finish. The user gets the result through email instead of through the HTTP response, which keeps the frontend snappy.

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

The CORS middleware on the backend is set to allow all origins so the frontend can talk to it. In a real production system I would lock this down to specific origins but for this assignment it is fine.

The thing that gave me the most trouble was the Google Sheets OAuth setup. You have to enable both the Sheets API and the Drive API in Google Cloud Console, then create an OAuth client of type Web application with the redirect URI pointing back at the local n8n callback, then add yourself as a test user on the consent screen. Missing any of those steps results in a vague error from n8n.

The second annoying thing was that when I pasted the expression like `={{ ... }}` into the Google Sheets node value fields in the n8n UI, n8n added another `=` in front, making the value `=={{ ... }}`. The whole expression then gets written to the sheet as a literal string starting with `=`, which Google Sheets then tries to interpret as a formula and shows #NAME? or #ERROR! in the cell. The fix is to make sure the field is in Expression mode first, then paste only `{{ ... }}` without the leading `=`, or paste `={{ ... }}` while in Fixed mode and let n8n convert it.

## Author

Md. Shadman Sakib Rahman
