from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import asyncio
import os
import markdown
import google.generativeai as genai
from duckduckgo_search import DDGS
from urllib.parse import quote

# Configure Gemini with Environment variable or fallback
API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_API_KEY_HERE")
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

app = FastAPI()

# Make static directory if not exists
os.makedirs("static", exist_ok=True)

class ChatMessage(BaseModel):
    message: str
    preferences: dict

class EmailRequest(BaseModel):
    email: str
    itinerary: str

# Helper search function
def perform_search(query: str, max_results=3):
    try:
        results = list(DDGS().text(query, max_results=max_results))
        if not results:
            return "No recent search results were found. Please use your own internal knowledge to provide recommendations."
        return "\n".join([f"- {r['title']}: {r['body']} (Source: {r.get('href', 'N/A')})" for r in results])
    except Exception:
        return "No recent data found. Please use your own internal knowledge to provide recommendations."

# Multi-Agent Workflow Core
async def run_research_agent(dest: str, duration: str, interests: str) -> str:
    """Research Agent: Queries live data and extracts search facts."""
    search_query = f"top attractions, restaurants, and hotels in {dest} for a {duration} trip focusing on {interests}"
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, perform_search, search_query, 8)

async def run_planner_agent(origin: str, dest: str, duration: str, budget: str, interests: str, research_data: str) -> str:
    """Planner Agent: Synthesizes facts and generates structured itinerary."""
    prompt = f"""
    You are the 'Planner Agent' in a Multi-Agent travel planning system.
    Create a highly personalized, detailed {duration} travel itinerary from {origin} to {dest} for a user interested in {interests} with a {budget} budget.
    
    You MUST ground your itinerary in these actual verified real-world search results:
    <search_results>
    {research_data}
    </search_results>
    
    Rules:
    1. Formulate the output in clean Markdown.
    2. At the very top, include a clickable Google Maps link for the destination (e.g., [View {dest} on Google Maps](https://www.google.com/maps/search/?api=1&query={quote(dest)})).
    3. For every specific attraction or restaurant you recommend, include an inline dynamic Google Maps link (e.g., [View on Google Maps](https://www.google.com/maps/search/?api=1&query=Attraction+Name+{quote(dest)})).
    4. Provide clear day-by-day sequencing.
    5. Do not include a cost breakdown here; the Budget Agent will append it.
    """
    response = model.generate_content(prompt)
    return response.text

async def run_budget_agent(itinerary: str, budget: str, dest: str) -> str:
    """Budget Agent: Reviews the plan and adds cost estimations matching the budget tier."""
    prompt = f"""
    You are the 'Budget Agent' in a Multi-Agent travel planning system.
    Review the following itinerary planned for {dest} with a {budget} budget:
    
    <itinerary>
    {itinerary}
    </itinerary>
    
    Tasks:
    1. Read the itinerary and estimate the cost breakdown (Accommodation, Dining, Sightseeing, Transport).
    2. Format the cost breakdown as a clean Markdown table.
    3. Ensure the estimated total matches a typical '{budget}' budget tier for this trip.
    4. Return the cost breakdown followed by a brief tip on how to save money in {dest}.
    """
    response = model.generate_content(prompt)
    return response.text

# Chat Endpoint utilizing Multi-Agent Workflow
@app.post("/api/chat")
async def chat(req: ChatMessage):
    msg = req.message.lower()
    origin = req.preferences.get("origin", "Seoul, South Korea")
    dest = req.preferences.get("destination", "Kyoto")
    budget = req.preferences.get("budget", "moderate")
    duration = req.preferences.get("duration", "3 Days")
    interests = req.preferences.get("interests", "Culture")
    
    if "plan" in msg or "itinerary" in msg:
        try:
            # 1. Research Agent
            research_data = await run_research_agent(dest, duration, interests)
            
            # 2. Planner Agent
            itinerary = await run_planner_agent(origin, dest, duration, budget, interests, research_data)
            
            # 3. Budget Agent
            budget_breakdown = await run_budget_agent(itinerary, budget, dest)
            
            # Combine Agent outputs
            full_response = f"{itinerary}\n\n---\n\n{budget_breakdown}"
            html_content = markdown.markdown(full_response)
            
            return JSONResponse({
                "type": "itinerary",
                "content": html_content
            })
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "Quota exceeded" in error_msg:
                user_msg = "Hold on! We've hit the free-tier rate limit for the AI model (5 requests per minute). Please wait about 30 seconds and try again."
            else:
                user_msg = f"Sorry, I encountered an error generating your itinerary: {error_msg}"
            return JSONResponse({
                "type": "text",
                "content": user_msg
            })
            
    if "hotel" in msg or "accommodation" in msg:
        query = f"best hotels in {dest} recommendations"
        try:
            results = list(DDGS().text(query, max_results=5))
            if not results:
                rag_context = "No live search results available. Please use your own internal knowledge to recommend 5 excellent hotels."
            else:
                rag_context = "\n".join([f"- {r['title']}: {r['body']} (Source: {r.get('href', 'N/A')})" for r in results])
            
            prompt = f"""
            You are an expert Virtual Travel Planner AI. 
            The user is traveling from {origin} to {dest}.
            They are looking for hotel recommendations on a {budget} budget.
            
            Use the following real search results to provide 5 excellent hotel recommendations. If the search results say "No live search results available", use your internal knowledge base instead.
            <search_results>
            {rag_context}
            </search_results>
            
            Rules:
            1. Format the output in Markdown.
            2. For EVERY single hotel recommendation, you MUST include a dynamic Google Maps search link formatted like: [View on Google Maps](https://www.google.com/maps/search/?api=1&query=Hotel+Name+{quote(dest)}).
            3. Include the Source link if provided in the search results. If you used your internal knowledge, state (Source: AI Knowledge Base).
            """
            
            response = model.generate_content(prompt)
            html_content = markdown.markdown(response.text)
            
            return JSONResponse({
                "type": "text",
                "content": html_content
            })
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "Quota exceeded" in error_msg:
                user_msg = "Hold on! We've hit the free-tier rate limit for the AI model (5 requests per minute). Please wait about 30 seconds and try again."
            else:
                user_msg = f"I tried searching for hotels, but I encountered an error: {error_msg}"
            return JSONResponse({
                "type": "text",
                "content": user_msg
            })
        
    # Basic conversation routing with LLM
    try:
        chat_prompt = f"You are a helpful travel assistant. The user is traveling to {dest} on a {budget} budget. The user says: '{msg}'. Reply briefly and helpfully in plain text (no markdown)."
        response = model.generate_content(chat_prompt)
        return JSONResponse({
            "type": "text",
            "content": response.text
        })
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "Quota exceeded" in error_msg:
            user_msg = "Hold on! We've hit the free-tier rate limit for the AI model (5 requests per minute). Please wait about 30 seconds and try again."
        else:
            user_msg = f"API Error: {error_msg}"
        return JSONResponse({
            "type": "text",
            "content": user_msg
        })

@app.post("/api/send_email")
async def send_email(req: EmailRequest):
    # Simulate email sending delay
    await asyncio.sleep(2)
    return JSONResponse({"status": "success", "message": f"Itinerary successfully sent to {req.email}!"})

# --- Model Context Protocol (MCP) Server Implementation ---
@app.get("/mcp/tools")
async def mcp_list_tools():
    """MCP endpoint: List tools available on this server."""
    return {
        "tools": [
            {
                "name": "generate_travel_itinerary",
                "description": "Generate a detailed personalized travel itinerary using RAG and a multi-agent system.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "origin": {"type": "string", "description": "The starting point city of the trip"},
                        "destination": {"type": "string", "description": "The destination city"},
                        "budget": {"type": "string", "description": "The budget tier (luxury, moderate, economy)"},
                        "duration": {"type": "string", "description": "Duration (e.g. 3 days, 1 week)"},
                        "interests": {"type": "string", "description": "Comma-separated interests (e.g. Culture, Food, Nature)"}
                    },
                    "required": ["origin", "destination", "budget", "duration"]
                }
            },
            {
                "name": "recommend_hotels",
                "description": "Get real-time grounded hotel recommendations based on destination and budget.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "origin": {"type": "string", "description": "The starting point city of the trip"},
                        "destination": {"type": "string", "description": "The destination city"},
                        "budget": {"type": "string", "description": "The budget tier (luxury, moderate, economy)"}
                    },
                    "required": ["destination", "budget"]
                }
            }
        ]
    }

@app.post("/mcp/tools/call")
async def mcp_call_tool(request: Request):
    """MCP endpoint: Call a tool on this server."""
    payload = await request.json()
    tool_name = payload.get("name")
    args = payload.get("arguments", {})
    
    if tool_name == "generate_travel_itinerary":
        origin = args.get("origin", "Seoul")
        dest = args.get("destination")
        budget = args.get("budget", "moderate")
        duration = args.get("duration", "3 Days")
        interests = args.get("interests", "Culture")
        
        if not dest:
            return {"content": [{"type": "text", "text": "Error: destination parameter is required."}], "isError": True}
            
        try:
            research_data = await run_research_agent(dest, duration, interests)
            itinerary = await run_planner_agent(origin, dest, duration, budget, interests, research_data)
            budget_breakdown = await run_budget_agent(itinerary, budget, dest)
            result_markdown = f"{itinerary}\n\n---\n\n{budget_breakdown}"
            return {"content": [{"type": "text", "text": result_markdown}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"Error executing tool: {str(e)}"}], "isError": True}
            
    elif tool_name == "recommend_hotels":
        origin = args.get("origin", "Seoul")
        dest = args.get("destination")
        budget = args.get("budget", "moderate")
        
        if not dest:
            return {"content": [{"type": "text", "text": "Error: destination parameter is required."}], "isError": True}
            
        try:
            query = f"best hotels in {dest} recommendations"
            results = list(DDGS().text(query, max_results=5))
            if not results:
                rag_context = "No live search results available."
            else:
                rag_context = "\n".join([f"- {r['title']}: {r['body']} (Source: {r.get('href', 'N/A')})" for r in results])
                
            prompt = f"""
            You are an expert Virtual Travel Planner AI. Expose 5 excellent hotel recommendations for {dest} with a {budget} budget based on:
            {rag_context}
            Provide maps links for each.
            """
            response = model.generate_content(prompt)
            return {"content": [{"type": "text", "text": response.text}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"Error recommending hotels: {str(e)}"}], "isError": True}
            
    return {"content": [{"type": "text", "text": f"Error: Unknown tool '{tool_name}'"}], "isError": True}

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
