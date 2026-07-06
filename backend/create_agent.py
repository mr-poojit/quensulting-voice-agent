import os
import json
import httpx
from dotenv import load_dotenv

# Load env variables
load_dotenv()

api_key = os.getenv("RETELL_API_KEY")
if not api_key:
    print("❌ Error: RETELL_API_KEY not found in .env file.")
    exit(1)

# Read conversational flow
flow_path = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "retellai",
    "conversational_flow.json"
)

try:
    with open(flow_path, "r", encoding="utf-8") as f:
        flow_data = json.load(f)
except Exception as e:
    print(f"❌ Error reading conversational_flow.json: {e}")
    exit(1)

print(f"Loaded flow: {flow_data.get('name')}")

# Map conversational_flow.json structure to Retell LLM payload
# Retell LLM states format:
states = []

# Make sure starting node (greeting) is the first state
nodes = flow_data.get("nodes", {})
node_keys = list(nodes.keys())
if "greeting" in node_keys:
    node_keys.remove("greeting")
    node_keys.insert(0, "greeting")

for key in node_keys:
    node = nodes[key]
    state = {
        "name": key,
        "state_prompt": node.get("prompt", "")
    }
    
    # Map edges
    edges = []
    for edge in node.get("edges", []):
        edges.append({
            "destination_state_name": edge.get("destination_node"),
            "description": edge.get("description") or edge.get("condition") or f"Transition to {edge.get('destination_node')}"
        })
    if edges:
        state["edges"] = edges
        
    states.append(state)

# Try to get ngrok tunnel URL automatically
ngrok_url = None
try:
    response = httpx.get("http://localhost:4040/api/tunnels", timeout=2.0)
    if response.status_code == 200:
        tunnels = response.json().get("tunnels", [])
        for tunnel in tunnels:
            if tunnel.get("proto") == "https":
                ngrok_url = tunnel.get("public_url")
                print(f"🔗 Detected active ngrok tunnel: {ngrok_url}")
                break
except Exception:
    pass

if not ngrok_url:
    print("⚠️ Could not auto-detect running ngrok tunnel.")
    ngrok_url = input("Please enter your public ngrok URL (e.g. https://xxxx.ngrok-free.app): ").strip()
    if not ngrok_url:
        print("❌ Error: Ngrok URL is required to register the booking tool.")
        exit(1)

# Clean ngrok URL trailing slash
ngrok_url = ngrok_url.rstrip("/")

# Retell LLM request payload
# Note: For Retell LLM, we define the prompt, states structure, and tools.
llm_payload = {
    "general_prompt": flow_data.get("general_prompt", "") + "\n\n## Current Date and Time: {{current_time_Asia/Kolkata}}\n",
    "states": states,
    "starting_state": "greeting",
    "start_speaker": "agent",
    "model": "gpt-4o",
    "general_tools": [
        {
            "type": "custom",
            "name": "book_appointment",
            "description": "Call this to book a dental appointment for the caller when they confirm all details (name, phone, service, date, time).",
            "url": f"{ngrok_url}/webhook/book-appointment",
            "method": "POST",
            "headers": {
                "ngrok-skip-browser-warning": "true"
            },
            "parameters": {
                "type": "object",
                "properties": {
                    "caller": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Full name of the caller"},
                            "phone": {"type": "string", "description": "Phone number of the caller"},
                            "email": {"type": "string", "description": "Email address of the caller"}
                        },
                        "required": ["name", "phone"]
                    },
                    "service": {"type": "string", "description": "Dental service requested"},
                    "preferred_date": {"type": "string", "description": "Preferred date (YYYY-MM-DD)"},
                    "preferred_time": {"type": "string", "description": "Preferred time slot (HH:MM)"},
                    "notes": {"type": "string", "description": "Additional notes"}
                },
                "required": ["caller", "service", "preferred_date", "preferred_time"]
            }
        }
    ]
}

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

print("Creating Retell LLM...")
llm_response = httpx.post(
    "https://api.retellai.com/create-retell-llm",
    json=llm_payload,
    headers=headers,
    timeout=30.0
)

print("Status Code (LLM):", llm_response.status_code)
if llm_response.status_code not in (200, 201):
    print("❌ Error creating Retell LLM:")
    print(llm_response.text)
    exit(1)

llm_data = llm_response.json()
llm_id = llm_data.get("llm_id")
print(f"✅ Retell LLM created successfully! ID: {llm_id}")

# Create Voice Agent with this LLM
agent_payload = {
    "agent_name": flow_data.get("name", "Dental Clinic Receptionist"),
    "response_engine": {
        "llm_id": llm_id,
        "type": "retell-llm"
    },
    "voice_id": "retell-Cimo",  # Professional Female Voice
    "language": "en-US",
    "webhook_url": f"{ngrok_url}/webhook/retell",
    "opt_out_sensitive_data_storage": False
}

print("Creating Voice Agent...")
agent_response = httpx.post(
    "https://api.retellai.com/create-agent",
    json=agent_payload,
    headers=headers,
    timeout=30.0
)

print("Status Code (Agent):", agent_response.status_code)
if agent_response.status_code not in (200, 201):
    print("❌ Error creating Voice Agent:")
    print(agent_response.text)
    exit(1)

agent_data = agent_response.json()
print("✅ Voice Agent created successfully!")
print(f"🤖 Agent ID: {agent_data.get('agent_id')}")
print(f"🗣️ Voice: {agent_data.get('voice_id')}")
print("\nYou can now check your agent on the Retell AI Dashboard!")
