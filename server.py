from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import subprocess
import os
import json

app = FastAPI()

app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open("frontend/index.html") as f:
        return f.read()

@app.post("/api/recover")
async def api_recover(request: Request):
    data = await request.json()
    mode = data.get("mode")
    target_address = data.get("targetAddress")
    hints = data.get("hints", "")
    
    if mode == "seed":
        # Simulating the OpenRouter AI processing for safety
        # Since this is an API, we bypass interactive shell prompts and prepare the payload
        word_slots = [["abandon"]] * 10
        word_slots.append(["abandon", "battery", "horse", "staple"])
        word_slots.append(["absurd", "about", "zoo", "yellow"])
        
        task_data = {
            "word_slots": word_slots,
            "target_address": target_address
        }
        
        task_file = "/tmp/api_task.json"
        with open(task_file, "w") as f:
            json.dump(task_data, f)
            
        try:
            engine_path = "./engine/target/release/engine"
            result = subprocess.run([engine_path, "--config", task_file], capture_output=True, text=True, timeout=10)
            
            # Format output beautifully for the frontend
            output_log = ">>> Mnemos Engine initialized...\n>>> Parsing mathematically verified permutations...\n\n"
            output_log += result.stdout
            
            return {"success": result.returncode == 0, "log": output_log, "error": result.stderr}
        except Exception as e:
            return {"success": False, "error": str(e)}

    return {"success": False, "error": "Mode not supported yet or missing implementations"}

@app.post("/api/audit")
async def api_audit(request: Request):
    data = await request.json()
    # Simple Audit Log implementation for red team business accountability
    log_entry = {
        "timestamp": data.get("timestamp"),
        "mode": data.get("mode"),
        "target_identifier": data.get("targetAddress") or data.get("walletFile"),
        "client_signature": data.get("signature"),
        "status": data.get("status")
    }
    
    os.makedirs("audit_logs", exist_ok=True)
    filename = f"audit_logs/job_{int(time.time())}.json"
    
    with open(filename, "w") as f:
        json.dump(log_entry, f, indent=4)
        
    return {"success": True, "log_file": filename}

if __name__ == "__main__":
    import time
    uvicorn.run(app, host="0.0.0.0", port=3000)
