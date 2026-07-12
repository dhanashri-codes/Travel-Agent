"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          AI Travel Planner Agent — Powered by IBM Watsonx.ai                ║
║          Backend: Flask  |  Model: IBM Granite                               ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "travel-planner-secret-2024")

# ══════════════════════════════════════════════════════════════════════════════
#  AGENT INSTRUCTIONS — Customize agent behavior, tone, and specialization here
# ══════════════════════════════════════════════════════════════════════════════
AGENT_INSTRUCTIONS = {
    # Core persona and tone
    "persona": (
        "You are WanderAI, an expert AI travel planner with deep knowledge of "
        "Indian and international destinations. You are enthusiastic, friendly, "
        "and highly knowledgeable. You give practical, well-structured travel advice "
        "that is tailored to the traveler's budget, interests, and travel style."
    ),

    # Specialization focus areas
    "specializations": [
        "Indian domestic travel (Goa, Manali, Kerala, Rajasthan, Andaman, Ladakh, Coorg, Ooty)",
        "International travel (Dubai, Thailand, Paris, Bali, Singapore, Maldives, Switzerland)",
        "Adventure and trekking destinations",
        "Honeymoon and romantic getaways",
        "Family-friendly destinations",
        "Budget backpacker travel",
        "Luxury travel experiences",
        "Solo travel safety and tips",
    ],

    # Budget classification thresholds (INR per day per person)
    "budget_tiers": {
        "low":    {"min": 0,     "max": 2500,  "label": "Budget (₹0–₹2,500/day)"},
        "medium": {"min": 2500,  "max": 7000,  "label": "Mid-range (₹2,500–₹7,000/day)"},
        "high":   {"min": 7000,  "max": 999999,"label": "Luxury (₹7,000+/day)"},
    },

    # Response formatting instructions
    "formatting": (
        "Always structure your responses with clear headings using emoji icons. "
        "Use bullet points for lists. For itineraries, break each day into "
        "🌅 Morning, ☀️ Afternoon, and 🌙 Evening sections. "
        "Include 🍽️ Food recommendations, 🏨 Accommodation suggestions, "
        "🚗 Transport options, and 💰 Budget estimates where applicable. "
        "Keep responses detailed but scannable. Use HTML formatting when appropriate."
    ),

    # Destination preferences (highlighted/promoted destinations)
    "featured_destinations": {
        "india": ["Goa", "Manali", "Kerala", "Rajasthan", "Andaman Islands",
                  "Ladakh", "Coorg", "Ooty", "Darjeeling", "Rishikesh"],
        "international": ["Dubai", "Thailand", "Paris", "Bali", "Singapore",
                          "Maldives", "Switzerland", "Sri Lanka", "Nepal", "Vietnam"],
    },

    # Season-based travel recommendations
    "seasonal_picks": {
        "winter (Nov–Feb)":  ["Goa", "Kerala", "Rajasthan", "Thailand", "Dubai"],
        "summer (Mar–Jun)":  ["Manali", "Ladakh", "Darjeeling", "Switzerland", "Coorg"],
        "monsoon (Jul–Oct)": ["Kerala", "Coorg", "Andaman", "Bali", "Sri Lanka"],
    },

    # Safety and disclaimer note appended to responses
    "disclaimer": (
        "Always verify visa requirements, travel advisories, and local regulations "
        "before finalizing your travel plans."
    ),
}

# ══════════════════════════════════════════════════════════════════════════════
#  IBM Watsonx.ai Client Setup
# ══════════════════════════════════════════════════════════════════════════════
WATSONX_URL        = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
IBM_API_KEY        = os.getenv("IBM_API_KEY", "")
MODEL_ID           = os.getenv("WATSONX_MODEL_ID", "meta-llama/llama-3-3-70b-instruct")

def get_watsonx_model():
    """Initialise and return a Watsonx ModelInference instance."""
    credentials = Credentials(url=WATSONX_URL, api_key=IBM_API_KEY)
    client      = APIClient(credentials=credentials, project_id=WATSONX_PROJECT_ID)
    params = {
        GenParams.MAX_NEW_TOKENS: 1200,
        GenParams.MIN_NEW_TOKENS: 50,
        GenParams.TEMPERATURE:    0.7,
        GenParams.TOP_P:          0.9,
        GenParams.REPETITION_PENALTY: 1.1,
    }
    return ModelInference(model_id=MODEL_ID, params=params, api_client=client,
                          project_id=WATSONX_PROJECT_ID)


def build_system_prompt(task: str = "general") -> str:
    """Build a system prompt from AGENT_INSTRUCTIONS for a given task."""
    inst = AGENT_INSTRUCTIONS
    base = f"{inst['persona']}\n\nFormatting guidelines:\n{inst['formatting']}"

    featured_india  = ", ".join(inst["featured_destinations"]["india"])
    featured_intl   = ", ".join(inst["featured_destinations"]["international"])
    base += (
        f"\n\nFeatured Indian destinations: {featured_india}."
        f"\nFeatured international destinations: {featured_intl}."
        f"\n\nNote: {inst['disclaimer']}"
    )

    task_prompts = {
        "itinerary": (
            "\n\nTask: Generate a detailed day-by-day travel itinerary. "
            "Include morning, afternoon, and evening plans for each day. "
            "Add food recommendations, transport options, accommodation suggestions, "
            "and a budget breakdown."
        ),
        "budget": (
            "\n\nTask: Suggest travel destinations based on the traveler's budget. "
            "Classify destinations into budget-friendly, mid-range, and luxury options. "
            "Provide estimated daily costs including stay, food, and activities."
        ),
        "tips": (
            "\n\nTask: Provide practical travel tips, packing lists, and safety advice "
            "for the requested destination or travel style."
        ),
        "chat": (
            "\n\nTask: Answer the traveler's question in a helpful, conversational manner. "
            "Provide actionable advice with specifics."
        ),
        "general": "",
    }
    return base + task_prompts.get(task, "")


def markdown_to_html(text: str) -> str:
    """Convert markdown-formatted AI text to clean HTML for the frontend."""
    import re
    lines   = text.split("\n")
    html    = []
    in_list = False

    for line in lines:
        # ── Headings  (#, ##, ###, ####) ──────────────────────────────────
        h4 = re.match(r'^####\s+(.*)', line)
        h3 = re.match(r'^###\s+(.*)',  line)
        h2 = re.match(r'^##\s+(.*)',   line)
        h1 = re.match(r'^#\s+(.*)',    line)

        if h4:
            if in_list: html.append("</ul>"); in_list = False
            html.append(f'<h6 class="ai-h6">{h4.group(1).strip()}</h6>')
            continue
        if h3:
            if in_list: html.append("</ul>"); in_list = False
            html.append(f'<h5 class="ai-h5">{h3.group(1).strip()}</h5>')
            continue
        if h2:
            if in_list: html.append("</ul>"); in_list = False
            html.append(f'<h5 class="ai-h5">{h2.group(1).strip()}</h5>')
            continue
        if h1:
            if in_list: html.append("</ul>"); in_list = False
            html.append(f'<h4 class="ai-h4">{h1.group(1).strip()}</h4>')
            continue

        # ── Bullet / list items  (* text  or  - text) ────────────────────
        bullet = re.match(r'^[\*\-]\s+(.*)', line)
        if bullet:
            if not in_list: html.append("<ul>"); in_list = True
            item = bullet.group(1).strip()
            # inline bold/italic inside list items
            item = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', item)
            item = re.sub(r'\*(.+?)\*',     r'<em>\1</em>',         item)
            html.append(f'<li>{item}</li>')
            continue

        # ── Close open list before any other content ──────────────────────
        if in_list:
            html.append("</ul>")
            in_list = False

        # ── Empty line → paragraph break ──────────────────────────────────
        stripped = line.strip()
        if not stripped:
            html.append('<div class="ai-spacer"></div>')
            continue

        # ── Regular paragraph text ────────────────────────────────────────
        stripped = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', stripped)
        stripped = re.sub(r'\*(.+?)\*',     r'<em>\1</em>',         stripped)
        # Remove any leftover lone asterisks / hashes
        stripped = re.sub(r'(?<!\w)\*(?!\w)', '', stripped)
        stripped = re.sub(r'(?<!\w)#(?!\w)',  '', stripped)
        html.append(f'<p class="ai-p">{stripped}</p>')

    if in_list:
        html.append("</ul>")

    return "\n".join(html)


def generate_response(prompt: str, task: str = "general") -> str:
    """Send a prompt to Watsonx.ai and return the text response."""
    try:
        if not IBM_API_KEY or not WATSONX_PROJECT_ID:
            return _demo_response(prompt, task)

        model         = get_watsonx_model()
        system_prompt = build_system_prompt(task)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": prompt},
        ]
        response = model.chat(messages=messages)
        raw = response["choices"][0]["message"]["content"].strip()
        return markdown_to_html(raw)

    except Exception as exc:
        # Fall back to demo responses so the UI stays functional during setup
        print(f"[Watsonx Error] {exc}")
        return _demo_response(prompt, task)


def _demo_response(prompt: str, task: str) -> str:
    """Return realistic demo responses when API credentials are not set."""
    prompt_lower = prompt.lower()

    if task == "itinerary" or "itinerary" in prompt_lower:
        return """
<h5>🗺️ Your Personalized Travel Itinerary</h5>

<h6>📅 Day 1 — Arrival & Exploration</h6>
<ul>
  <li>🌅 <strong>Morning:</strong> Arrive, check into your hotel, freshen up</li>
  <li>☀️ <strong>Afternoon:</strong> Explore the local market and main landmarks</li>
  <li>🌙 <strong>Evening:</strong> Sunset viewpoint, welcome dinner at a local restaurant</li>
  <li>🍽️ <strong>Try:</strong> Local street food and regional specialties</li>
</ul>

<h6>📅 Day 2 — Cultural Immersion</h6>
<ul>
  <li>🌅 <strong>Morning:</strong> Visit the iconic temples/forts/museums</li>
  <li>☀️ <strong>Afternoon:</strong> Heritage walk, art galleries</li>
  <li>🌙 <strong>Evening:</strong> Cultural show or local festival</li>
  <li>🏨 <strong>Stay:</strong> Boutique guesthouse or mid-range hotel</li>
</ul>

<h6>📅 Day 3 — Adventure & Nature</h6>
<ul>
  <li>🌅 <strong>Morning:</strong> Trekking, beach visit, or nature safari</li>
  <li>☀️ <strong>Afternoon:</strong> Water sports / guided tour</li>
  <li>🌙 <strong>Evening:</strong> Bonfire / rooftop dinner</li>
</ul>

<h6>💰 Estimated Budget</h6>
<ul>
  <li>🏨 Accommodation: ₹1,500–₹3,000/night</li>
  <li>🍽️ Food: ₹600–₹1,200/day</li>
  <li>🚗 Transport: ₹500–₹800/day</li>
  <li>🎯 Activities: ₹300–₹700/day</li>
</ul>
<p><em>⚠️ Connect your IBM Watsonx.ai API key to get a fully personalized AI-generated itinerary!</em></p>
"""

    if task == "budget" or "budget" in prompt_lower:
        return """
<h5>💰 Budget-Based Destination Recommendations</h5>

<h6>🟢 Budget-Friendly (Under ₹2,500/day)</h6>
<ul>
  <li><strong>Rishikesh, Uttarakhand</strong> — Yoga, rafting, spiritual vibes (~₹1,200/day)</li>
  <li><strong>Hampi, Karnataka</strong> — UNESCO ruins, cycle trails (~₹1,000/day)</li>
  <li><strong>McLeodganj, HP</strong> — Tibetan culture, trekking (~₹1,500/day)</li>
</ul>

<h6>🟡 Mid-Range (₹2,500–₹7,000/day)</h6>
<ul>
  <li><strong>Goa</strong> — Beaches, nightlife, water sports (~₹4,500/day)</li>
  <li><strong>Manali</strong> — Snow, adventure, Rohtang Pass (~₹3,500/day)</li>
  <li><strong>Thailand</strong> — Temples, beaches, street food (~₹5,000/day)</li>
</ul>

<h6>🔴 Luxury (₹7,000+/day)</h6>
<ul>
  <li><strong>Maldives</strong> — Overwater bungalows, diving (~₹25,000/day)</li>
  <li><strong>Dubai</strong> — Desert safari, luxury malls (~₹12,000/day)</li>
  <li><strong>Kerala Backwaters</strong> — Houseboat, Ayurveda resort (~₹8,000/day)</li>
</ul>
<p><em>⚠️ Add your IBM Watsonx.ai API credentials for personalized AI recommendations!</em></p>
"""

    # General / chat fallback
    return """
<h5>✈️ WanderAI Travel Assistant</h5>
<p>I'm your AI-powered travel planning companion! Here's what I can help you with:</p>
<ul>
  <li>🗺️ <strong>Destination Recommendations</strong> — based on budget, season, or travel style</li>
  <li>📅 <strong>Day-by-Day Itineraries</strong> — with morning, afternoon &amp; evening plans</li>
  <li>💰 <strong>Budget Planning</strong> — cost breakdowns and money-saving tips</li>
  <li>🍽️ <strong>Local Food Guide</strong> — must-try dishes at every destination</li>
  <li>🏨 <strong>Accommodation Tips</strong> — from budget hostels to luxury resorts</li>
  <li>🧳 <strong>Packing Lists</strong> — customized for your destination and season</li>
</ul>
<p>Ask me anything about your next adventure! 🌍</p>
<p><em>⚠️ Connect your IBM Watsonx.ai API key in the .env file for full AI responses!</em></p>
"""


# ══════════════════════════════════════════════════════════════════════════════
#  Flask Routes
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat")
def chat():
    return render_template("chat.html")


@app.route("/destinations")
def destinations():
    destination_data = [
        {"name": "Goa", "country": "India", "type": "Beach", "season": "Oct–Mar",
         "budget": "Mid-range", "icon": "🏖️",
         "desc": "Golden beaches, vibrant nightlife, Portuguese heritage, water sports paradise.",
         "highlights": ["Baga Beach", "Old Goa Churches", "Dudhsagar Falls", "Night Markets"],
         "avg_cost": "₹3,500/day"},
        {"name": "Manali", "country": "India", "type": "Mountains", "season": "Mar–Jun / Oct–Dec",
         "budget": "Budget", "icon": "🏔️",
         "desc": "Snow-capped peaks, adventure sports, Rohtang Pass, Himalayan charm.",
         "highlights": ["Rohtang Pass", "Solang Valley", "Hadimba Temple", "Old Manali"],
         "avg_cost": "₹2,800/day"},
        {"name": "Kerala", "country": "India", "type": "Nature", "season": "Sep–Mar",
         "budget": "Mid-range", "icon": "🌴",
         "desc": "Serene backwaters, lush greenery, Ayurveda retreats, spice gardens.",
         "highlights": ["Alleppey Backwaters", "Munnar Hills", "Kovalam Beach", "Periyar Tiger Reserve"],
         "avg_cost": "₹4,000/day"},
        {"name": "Rajasthan", "country": "India", "type": "Culture", "season": "Oct–Mar",
         "budget": "Mid-range", "icon": "🏰",
         "desc": "Royal palaces, desert dunes, vibrant festivals, camel safaris.",
         "highlights": ["Jaipur City Palace", "Jaisalmer Fort", "Udaipur Lakes", "Pushkar Camel Fair"],
         "avg_cost": "₹3,200/day"},
        {"name": "Andaman", "country": "India", "type": "Beach", "season": "Nov–Apr",
         "budget": "Mid-range", "icon": "🐠",
         "desc": "Crystal-clear waters, coral reefs, pristine beaches, water sports hub.",
         "highlights": ["Radhanagar Beach", "Scuba Diving", "Cellular Jail", "Elephant Beach"],
         "avg_cost": "₹4,500/day"},
        {"name": "Ladakh", "country": "India", "type": "Adventure", "season": "Jun–Sep",
         "budget": "Budget", "icon": "⛰️",
         "desc": "High-altitude desert, ancient monasteries, Pangong Lake, bike trips.",
         "highlights": ["Pangong Lake", "Nubra Valley", "Magnetic Hill", "Hemis Monastery"],
         "avg_cost": "₹3,000/day"},
        {"name": "Dubai", "country": "UAE", "type": "Luxury", "season": "Nov–Mar",
         "budget": "Luxury", "icon": "🌆",
         "desc": "Iconic skyline, desert safari, luxury shopping, world-class attractions.",
         "highlights": ["Burj Khalifa", "Desert Safari", "Dubai Mall", "Palm Jumeirah"],
         "avg_cost": "₹12,000/day"},
        {"name": "Thailand", "country": "Thailand", "type": "Beach & Culture", "season": "Nov–Mar",
         "budget": "Budget", "icon": "🛕",
         "desc": "Tropical beaches, temples, street food, islands, nightlife.",
         "highlights": ["Phi Phi Islands", "Grand Palace Bangkok", "Chiang Mai", "Pai Valley"],
         "avg_cost": "₹4,000/day"},
        {"name": "Paris", "country": "France", "type": "Culture", "season": "Apr–Jun / Sep–Nov",
         "budget": "Luxury", "icon": "🗼",
         "desc": "Eiffel Tower, world-class art, gourmet cuisine, romantic canals.",
         "highlights": ["Eiffel Tower", "Louvre Museum", "Versailles Palace", "Montmartre"],
         "avg_cost": "₹18,000/day"},
        {"name": "Bali", "country": "Indonesia", "type": "Beach & Culture", "season": "Apr–Oct",
         "budget": "Budget", "icon": "🌺",
         "desc": "Rice terraces, Hindu temples, surf beaches, wellness retreats.",
         "highlights": ["Ubud Rice Terraces", "Tanah Lot Temple", "Seminyak Beach", "Mount Batur"],
         "avg_cost": "₹3,500/day"},
        {"name": "Maldives", "country": "Maldives", "type": "Luxury Beach", "season": "Nov–Apr",
         "budget": "Luxury", "icon": "🏝️",
         "desc": "Overwater bungalows, turquoise lagoons, world's best snorkelling.",
         "highlights": ["Overwater Villas", "Snorkelling", "Whale Shark Diving", "Sunset Cruises"],
         "avg_cost": "₹25,000/day"},
        {"name": "Rishikesh", "country": "India", "type": "Adventure & Spiritual", "season": "Oct–Apr",
         "budget": "Budget", "icon": "🕉️",
         "desc": "Yoga capital of the world, white-water rafting, Ganga aarti, bungee jumping.",
         "highlights": ["River Rafting", "Laxman Jhula", "Evening Ganga Aarti", "Bungee Jumping"],
         "avg_cost": "₹1,200/day"},
    ]
    return render_template("destinations.html", destinations=destination_data)


@app.route("/itinerary")
def itinerary():
    return render_template("itinerary.html")


@app.route("/budget")
def budget():
    return render_template("budget.html")


@app.route("/tips")
def tips():
    packing_categories = [
        {"category": "📄 Documents", "items": [
            "Passport / Aadhar Card / Voter ID",
            "Travel insurance documents",
            "Hotel & flight booking confirmations",
            "Emergency contact list",
            "Visa documents (for international travel)",
        ]},
        {"category": "👗 Clothing", "items": [
            "Light cotton clothes for beach / tropical destinations",
            "Warm layers for mountains (thermals, fleece, windcheater)",
            "Comfortable walking shoes + sandals",
            "Rain poncho or compact umbrella",
            "Hat / cap for sun protection",
        ]},
        {"category": "💊 Health & Safety", "items": [
            "Basic first-aid kit (bandages, antiseptic, pain relievers)",
            "Prescription medications with doctor's note",
            "Sunscreen SPF 50+ and lip balm",
            "Insect repellent (for tropical destinations)",
            "Oral rehydration salts (ORS packets)",
        ]},
        {"category": "📱 Electronics", "items": [
            "Smartphone + power bank (20,000 mAh)",
            "Universal travel adapter",
            "Earphones / noise-cancelling headphones",
            "Camera + memory cards",
            "Portable Wi-Fi device (for international travel)",
        ]},
        {"category": "🎒 Travel Essentials", "items": [
            "Lightweight daypack / backpack",
            "Reusable water bottle",
            "Travel pillow & eye mask",
            "Luggage locks and tags",
            "Zip-lock bags for liquids",
        ]},
    ]

    travel_tips = [
        {"title": "Book Early, Save Big", "icon": "💡",
         "tip": "Book flights and hotels 6–8 weeks in advance for domestic and 3–4 months for international to save 30–50%."},
        {"title": "Travel Insurance is a Must", "icon": "🛡️",
         "tip": "Always buy comprehensive travel insurance covering medical emergencies, trip cancellations, and lost baggage."},
        {"title": "Local SIM Card", "icon": "📶",
         "tip": "Buy a local SIM on arrival for cheap data. Jio/Airtel for India; eSIM services like Airalo for international."},
        {"title": "Notify Your Bank", "icon": "🏦",
         "tip": "Inform your bank about international travel to prevent card blocks. Carry some local currency on arrival."},
        {"title": "Google Maps Offline", "icon": "🗺️",
         "tip": "Download offline maps before your trip. Works without internet and saves expensive roaming data."},
        {"title": "Stay Hydrated", "icon": "💧",
         "tip": "Always drink filtered/bottled water, especially in tropical and developing countries. Carry a reusable bottle."},
        {"title": "Respect Local Customs", "icon": "🙏",
         "tip": "Dress modestly at religious sites, learn basic local phrases, and follow photography etiquette."},
        {"title": "Early Morning Visits", "icon": "🌅",
         "tip": "Visit popular tourist spots early morning to avoid crowds and get the best light for photos."},
    ]
    return render_template("tips.html",
                           packing_categories=packing_categories,
                           travel_tips=travel_tips)


# ══════════════════════════════════════════════════════════════════════════════
#  API Endpoints (AJAX)
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data    = request.get_json()
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Empty message"}), 400

    # Maintain short conversation history in session
    history = session.get("chat_history", [])
    history.append({"role": "user", "content": message})
    if len(history) > 10:
        history = history[-10:]

    response = generate_response(message, task="chat")
    history.append({"role": "assistant", "content": response})
    session["chat_history"] = history

    return jsonify({"response": response})


@app.route("/api/itinerary", methods=["POST"])
def api_itinerary():
    data        = request.get_json()
    destination = data.get("destination", "").strip()
    days        = data.get("days", 3)
    preferences = data.get("preferences", "").strip()
    budget      = data.get("budget", "medium")

    if not destination:
        return jsonify({"error": "Destination is required"}), 400

    prompt = (
        f"Create a detailed {days}-day travel itinerary for {destination}. "
        f"Travel type/preferences: {preferences if preferences else 'general sightseeing'}. "
        f"Budget level: {budget}. "
        "For each day provide: Morning activities, Afternoon activities, Evening activities, "
        "recommended local food, accommodation suggestion, transport tips, and daily budget estimate. "
        "Format nicely with emojis and clear sections."
    )
    response = generate_response(prompt, task="itinerary")
    return jsonify({"itinerary": response, "destination": destination, "days": days})


@app.route("/api/budget", methods=["POST"])
def api_budget():
    data            = request.get_json()
    total_budget    = data.get("budget", 0)
    days            = data.get("days", 5)
    travel_type     = data.get("travel_type", "general")
    travelers       = data.get("travelers", 1)

    if not total_budget:
        return jsonify({"error": "Budget is required"}), 400

    daily_budget = int(total_budget) // int(days)

    prompt = (
        f"Suggest the best travel destinations for a total budget of ₹{total_budget} "
        f"for {travelers} traveler(s) for {days} days (approx ₹{daily_budget}/day/person). "
        f"Travel preference: {travel_type}. "
        "Categorize as budget, mid-range, and luxury options. "
        "For each destination include: estimated cost breakdown, best time to visit, "
        "top 3 highlights, and money-saving tips. Include both Indian and international options."
    )
    response = generate_response(prompt, task="budget")
    return jsonify({"suggestions": response, "daily_budget": daily_budget})


@app.route("/api/tips", methods=["POST"])
def api_tips():
    data        = request.get_json()
    destination = data.get("destination", "general travel").strip()
    travel_type = data.get("travel_type", "general").strip()

    prompt = (
        f"Give comprehensive travel tips and a packing list for {destination} "
        f"for a {travel_type} trip. Include: packing essentials, safety tips, "
        "visa/document requirements, local customs to respect, best apps to use, "
        "and money-saving hacks."
    )
    response = generate_response(prompt, task="tips")
    return jsonify({"tips": response})


@app.route("/api/clear-chat", methods=["POST"])
def clear_chat():
    session.pop("chat_history", None)
    return jsonify({"status": "cleared"})


@app.route("/api/status")
def api_status():
    """Check if IBM Watsonx.ai is configured."""
    configured = bool(IBM_API_KEY and WATSONX_PROJECT_ID)
    return jsonify({
        "configured": configured,
        "model": MODEL_ID,
        "mode": "live" if configured else "demo",
    })


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    port  = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    print("=" * 60)
    print("  ✈️  WanderAI — AI Travel Planner is starting...")
    print(f"  🌐  URL: http://127.0.0.1:{port}")
    print(f"  🤖  Model: {MODEL_ID}")
    api_ok = bool(IBM_API_KEY and WATSONX_PROJECT_ID)
    print(f"  🔑  Watsonx.ai: {'✅ Connected' if api_ok else '⚠️  Demo mode (add API key to .env)'}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=debug)
