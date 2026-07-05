# Itinera - Virtual Travel Planner AI 🌍✈️

Itinera is a modern, AI-powered travel planning application that generates highly personalized, real-time travel itineraries and hotel recommendations. By leveraging a state-of-the-art **Retrieval-Augmented Generation (RAG)** pipeline, it eliminates AI hallucinations and grounds all travel recommendations in actual, current web-search data.

---

## 📌 The Problem
Planning a trip is often an overwhelming experience. Travelers face several distinct challenges:
1. **Information Overload**: Spending hours browsing dozens of travel blogs, review platforms, and forums.
2. **Outdated Recommendations**: Booking guides or reviews that refer to permanently closed businesses or outdated pricing.
3. **AI Hallucinations**: Standard LLMs often hallucinate nonexistent hotels, routes, and attractions because their training data is static and frozen.

---

## 💡 The Solution: Itinera
Itinera solves these challenges by combining stateful user preferences, real-time web verification, and advanced generative AI:
* **Conversational AI Assistant**: Chat naturally to build, refine, or tweak your trip.
* **Retrieval-Augmented Generation (RAG)**: Integrates live web searches via DuckDuckGo to pull up-to-date attractions, restaurants, and hotel data for your chosen destination.
* **Dynamic Navigation Mapping**: Automatically embeds clickable Google Maps search links for every recommended attraction, restaurant, and hotel.
* **Stateful Preferences**: Keeps track of your Origin, Destination, Budget, Duration, and Interests on the side panel.
* **Instant Exports**: Review, download, and save your generated itinerary as a **PDF**, **DOC**, or mock-email it.
* **Premium Glassmorphic UI**: Beautiful, interactive web interface using a sage/teal palette, ambient animated backdrop glow, and fluid transitions.

---

## 🏗️ Architecture

Itinera uses a modern client-server architecture powered by a **Multi-Agent AI Workflow**. The frontend communicates with a Python FastAPI backend, which implements the RAG pipeline and agent orchestration using Google Gemini and DuckDuckGo Search.

### 🤖 Multi-Agent System
The backend utilizes three specialized AI agents working in sequence to generate the perfect itinerary:
1. **Research Agent**: Queries live web data (via DuckDuckGo) to extract real-time facts about attractions, restaurants, and hotels for the destination.
2. **Planner Agent**: Synthesizes the researched facts with user preferences (origin, destination, budget, duration, interests) to generate a highly personalized, structured markdown itinerary.
3. **Budget Agent**: Reviews the generated itinerary and estimates a realistic cost breakdown matching the user's budget tier, ensuring financial practicality.

### Component Architecture

```mermaid
flowchart TD
    subgraph UI ["Client (Frontend Layer)"]
        HTML["index.html (Structure)"]
        CSS["style.css (Teal Glassmorphic Styling)"]
        JS["script.js (State, Export, API Call logic)"]
    end

    subgraph Server ["Server (FastAPI Backend Layer)"]
        API["FastAPI App (main.py)"]
        RAG["RAG Pipeline Controller"]
        MD["Markdown to HTML Parser"]
    end

    subgraph Services ["External API Layer"]
        DDG["DuckDuckGo Search API"]
        Gemini["Google Gemini 2.5 Flash API"]
    end

    JS <-->|"JSON over HTTP POST /api/chat"| API
    API --> RAG
    RAG -->|"Query Verification"| DDG
    DDG -->|"Search Context"| RAG
    RAG -->|"Augmented Prompt"| Gemini
    Gemini -->|"Response Markdown"| RAG
    RAG --> MD
    MD -->|"Safe HTML Output"| API
```


### System Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User as User (Browser)
    participant FE as Frontend Client
    participant BE as FastAPI Backend
    participant DDG as DuckDuckGo Search API
    participant Gem as Gemini 2.5 Flash API

    User->>FE: Fills preferences & asks: "Plan my itinerary"
    FE->>BE: POST /api/chat (Message + User Preferences)
    Note over BE: Formulates live search query:<br/>"top attractions in Destination for Duration"
    BE->>DDG: text(search_query)
    DDG-->>BE: Returns real-time search snippets & URLs
    Note over BE: Augments prompt with search results & constraints
    BE->>Gem: generate_content(prompt + search_results)
    Gem-->>BE: Returns structured Markdown response
    Note over BE: Converts Markdown to HTML using 'markdown' library
    BE-->>FE: Returns JSON (HTML Content + Itinerary flag)
    FE->>User: Renders beautiful itinerary with maps links & download options
```

---

## 🛠️ Tech Stack

* **Backend**: Python 3.9+, FastAPI (Asynchronous Web Framework)
* **AI Engine**: Google Gemini 2.5 Flash API (`google-generativeai`)
* **Search Integration**: DuckDuckGo Search (`duckduckgo-search` / `ddgs`)
* **Frontend**: Semantic HTML5, Vanilla CSS (CSS variables, dynamic keyframes, glassmorphism), Vanilla JavaScript
* **Libraries**: 
  * `html2pdf.js` (Client-side PDF compilation)
  * `markdown` (Python library for rendering server-side Markdown into safe HTML)

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.9 or higher installed.
- A Google Gemini API Key. You can get one from the [Google AI Studio](https://aistudio.google.com/).

### Installation

1. **Clone the project files** or navigate to the workspace directory.
2. **Install backend dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure your Gemini API Key**:
   Open [main.py](file:///c:/1PBA/trav%20age/main.py) and locate line 13:
   ```python
   genai.configure(api_key="YOUR_API_KEY_HERE")
   ```
   Replace `"YOUR_API_KEY_HERE"` with your actual Gemini API Key.

4. **Launch the FastAPI Uvicorn Server**:
   ```bash
   uvicorn main:app --reload
   ```

5. **Access Itinera**:
   Open your browser and navigate to `http://127.0.0.1:8000`.

---


## 🔌 Model Context Protocol (MCP) Integration

Itinera exposes a fully compliant **Model Context Protocol (MCP)** server over HTTP, allowing other AI assistants and external applications to seamlessly integrate with Itinera's travel planning capabilities.

### Where and How We Use MCP
The MCP integration acts as an API bridge that standardizes how external clients (like other LLMs, IDE agents, or Claude Desktop) can call our backend tools without needing to understand the underlying multi-agent logic.

- **Discovery (List Tools)**: Send a `GET` request to `http://127.0.0.1:8000/mcp/tools` to discover available functions.
- **Execution (Call Tool)**: Send a `POST` request to `http://127.0.0.1:8000/mcp/tools/call` to execute a specific function.

**Available MCP Tools:**
* `generate_travel_itinerary`: Triggers the full **Multi-Agent workflow** (Research -> Planner -> Budget) and returns a formatted markdown itinerary. External bots can use this to instantly plan trips for their users.
* `recommend_hotels`: Triggers a focused search to provide real-time, grounded hotel options for a target destination and budget.

By exposing these endpoints, Itinera operates not just as a standalone web app, but as a specialized travel-planning tool accessible to a larger ecosystem of AI agents.
