# ✈️ WanderAI — AI-Powered Travel Planner

> **Intelligent travel planning powered by IBM Watsonx.ai and IBM Granite models**

WanderAI is a full-stack web application that acts as your personal AI travel agent. It suggests destinations, generates day-wise itineraries, calculates budgets, and gives travel tips — all powered by IBM Granite running on IBM Watsonx.ai.

---

## 📸 Features

| Page | Description |
|------|-------------|
| 🏠 **Home** | Welcome page with hero section, feature overview, and destination previews |
| 💬 **Chat** | Real-time AI travel chat with conversation history and quick-start chips |
| 🗺️ **Destinations** | 12+ filterable destination cards with highlights, seasons, and budget info |
| 📅 **Itinerary Generator** | Day-wise itinerary with morning/afternoon/evening plans, food, hotel, and transport |
| 💰 **Budget Calculator** | AI destination suggestions based on your total budget with cost breakdowns |
| 💡 **Travel Tips** | Packing checklist, pro tips, seasonal guide, and AI custom tips per destination |

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+ · Flask 3.0
- **AI:** IBM Watsonx.ai · IBM Granite (`ibm/granite-3-3-8b-instruct`)
- **Frontend:** Bootstrap 5.3 · Vanilla JS · Custom CSS
- **Configuration:** `python-dotenv` for secure API key management

---

## 🚀 Quick Start

### 1. Clone / Download the project

```bash
git clone <your-repo-url>
cd travel-planner
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
# Copy the example file
cp .env.example .env
```

Then edit `.env` and fill in your credentials:

```env
IBM_API_KEY=your_ibm_cloud_api_key_here
WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
FLASK_SECRET_KEY=any-random-string-here
```

> **Note:** If you don't add credentials, the app runs in **Demo mode** with pre-written sample responses. All UI features still work.

### 5. Run the application

```bash
python app.py
```

Open your browser at: **http://127.0.0.1:5000**

---

## 🔑 Getting IBM Watsonx.ai Credentials

### IBM Cloud API Key
1. Go to [https://cloud.ibm.com/iam/apikeys](https://cloud.ibm.com/iam/apikeys)
2. Click **Create an IBM Cloud API key**
3. Copy the key and paste it as `IBM_API_KEY` in your `.env`

### Watsonx.ai Project ID
1. Go to [https://dataplatform.cloud.ibm.com](https://dataplatform.cloud.ibm.com)
2. Create a new project or open an existing one
3. Go to **Manage → General** and copy the **Project ID**
4. Paste it as `WATSONX_PROJECT_ID` in your `.env`

### Watsonx.ai URL
Use the region your instance is in:
| Region | URL |
|--------|-----|
| US South (Dallas) | `https://us-south.ml.cloud.ibm.com` |
| EU (Frankfurt) | `https://eu-de.ml.cloud.ibm.com` |
| UK (London) | `https://eu-gb.ml.cloud.ibm.com` |
| Asia Pacific (Tokyo) | `https://jp-tok.ml.cloud.ibm.com` |

---

## 🎛️ Customizing the AI Agent

Open `app.py` and find the `AGENT_INSTRUCTIONS` dictionary near the top. You can customize:

```python
AGENT_INSTRUCTIONS = {
    "persona": "Change the AI's name, tone, and personality here",
    "specializations": ["Add your focus areas here"],
    "budget_tiers": { ... },      # Adjust budget thresholds (INR/day)
    "featured_destinations": { }, # Change which destinations are promoted
    "seasonal_picks": { },        # Update seasonal recommendations
    "formatting": "Change how responses are structured",
    "disclaimer": "Update the legal disclaimer",
}
```

---

## 📁 Project Structure

```
travel-planner/
├── app.py                    # Flask backend + AI agent
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .env                      # Your credentials (never commit this!)
├── README.md                 # This file
├── templates/
│   ├── base.html             # Base layout (navbar, footer)
│   ├── index.html            # Home page
│   ├── chat.html             # AI chat page
│   ├── destinations.html     # Destinations explorer
│   ├── itinerary.html        # Itinerary generator
│   ├── budget.html           # Budget calculator
│   └── tips.html             # Travel tips & packing
└── static/
    ├── css/
    │   └── style.css         # Custom styles (dark mode, cards, chat)
    └── js/
        └── main.js           # Dark mode toggle, API status, animations
```

---

## 🌐 Deployment

### Deploy to Render (Free Tier)

1. Push your code to GitHub (make sure `.env` is in `.gitignore`)
2. Go to [https://render.com](https://render.com) and create a **Web Service**
3. Connect your GitHub repository
4. Set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Add environment variables in Render's dashboard (same as your `.env`)

### Deploy to Railway

```bash
# Install Railway CLI
npm i -g @railway/cli
railway login
railway init
railway up
```
Add your environment variables via the Railway dashboard.

### Deploy to IBM Code Engine

```bash
# Build container
docker build -t wanderai .
ibmcloud ce application create --name wanderai \
  --image wanderai \
  --env IBM_API_KEY=xxx \
  --env WATSONX_PROJECT_ID=xxx
```

---

## 🐳 Docker

```dockerfile
# Dockerfile (create in project root)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t wanderai .
docker run -p 5000:5000 --env-file .env wanderai
```

---

## 🔒 Security Notes

- **Never commit your `.env` file** — add it to `.gitignore`
- The `.env.example` file is safe to commit (no real credentials)
- API keys are loaded via `python-dotenv` and never exposed to the frontend
- Flask sessions are used server-side for chat history

---

## 🤖 AI Capabilities

The WanderAI agent (IBM Granite) can:

| Capability | Details |
|-----------|---------|
| 🗺️ Destination suggestions | By budget, season, travel type |
| 📅 Day-wise itineraries | With morning / afternoon / evening plans |
| 🍽️ Food recommendations | Local specialties per destination |
| 🏨 Accommodation tips | Hostels to luxury resorts |
| 🚗 Transport advice | Local transport, taxis, rental |
| 💰 Budget breakdowns | Daily cost estimates per category |
| 🧳 Packing guides | Destination-specific checklists |
| ℹ️ Visa & safety info | General entry requirements and tips |

---

## 📝 License

MIT License — free to use and modify.

---

*Built with ❤️ using IBM Watsonx.ai and IBM Granite models*
