from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from blockchain import Blockchain, Transaction, DataSource, OperationType
from trust_engine import TrustEngine
import json
import os
from datetime import datetime, timezone

app = FastAPI(title="Provenant Core API")

# Persistence settings
LEDGER_FILE = "ledger_storage.json"
DATASET_FILE = "datasets_storage.json"

# In-memory instances (will be synced with files)
blockchain = Blockchain()
trust_engine = TrustEngine()
datasets = {}
trust_history = {}

def load_data():
    global datasets, trust_history
    if os.path.exists(DATASET_FILE):
        with open(DATASET_FILE, "r") as f:
            data = json.load(f)
            datasets = data.get("datasets", {})
            # history timestamps need to be converted back to datetime if necessary, 
            # but we'll handle that in the objects.
            trust_history = data.get("history", {})

    if os.path.exists(LEDGER_FILE):
        with open(LEDGER_FILE, "r") as f:
            chain_data = json.load(f)
            # Reconstruct blockchain
            blockchain.chain = [Transaction(**tx) for tx in chain_data]

def save_data():
    with open(DATASET_FILE, "w") as f:
        json.dump({"datasets": datasets, "history": trust_history}, f, default=str)
    
    with open(LEDGER_FILE, "w") as f:
        json.dump([tx.model_dump(mode="json") for tx in blockchain.chain], f)

# Initial load
load_data()

class IngestRequest(BaseModel):
    name: str
    source_type: DataSource
    data_type: str

class TransformRequest(BaseModel):
    data_id: str
    transform_type: str
    description: str

class AccessRequest(BaseModel):
    data_id: str
    accessor: str
    is_anomalous: bool

@app.get("/health")
def health():
    return {"status": "running", "timestamp": datetime.now(timezone.utc)}

@app.get("/datasets")
def get_datasets():
    return datasets

@app.get("/history/{data_id}")
def get_history(data_id: str):
    history = blockchain.get_history(data_id)
    return [tx.model_dump() for tx in history]

@app.get("/trust-history/{data_id}")
def get_trust_history(data_id: str):
    return trust_history.get(data_id, [])

@app.post("/ingest")
def ingest(req: IngestRequest):
    data_id = f"AID-{os.urandom(2).hex().upper()}"
    
    score = trust_engine.calculate_score(req.source_type, 0, 0)
    classification = trust_engine.classify_trust(score)
    
    meta = {
        "name": req.name,
        "source": req.source_type,
        "data_type": req.data_type,
        "transform_count": 0,
        "unusual_access": 0,
        "trust_score": score,
        "classification": classification,
        "last_updated": datetime.now(timezone.utc).isoformat()
    }
    
    datasets[data_id] = meta
    trust_history[data_id] = [{"timestamp": datetime.now(timezone.utc).isoformat(), "score": score}]
    
    blockchain.add_transaction({
        "data_id": data_id,
        "source_name": req.name,
        "source_type": req.source_type,
        "operation": OperationType.INGEST,
        "trust_score": score,
        "details": {"format": req.data_type}
    })
    
    save_data()
    return {"data_id": data_id, "score": score, "classification": classification}

@app.post("/transform")
def transform(req: TransformRequest):
    if req.data_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    meta = datasets[req.data_id]
    meta["transform_count"] += 1
    meta["last_updated"] = datetime.now(timezone.utc).isoformat()
    
    score = trust_engine.calculate_score(meta["source"], meta["transform_count"], meta["unusual_access"])
    meta["trust_score"] = score
    meta["classification"] = trust_engine.classify_trust(score)
    
    trust_history[req.data_id].append({"timestamp": datetime.now(timezone.utc).isoformat(), "score": score})
    
    blockchain.add_transaction({
        "data_id": req.data_id,
        "source_name": meta["name"],
        "source_type": meta["source"],
        "operation": OperationType.UPDATE,
        "trust_score": score,
        "transformation_notes": f"[{req.transform_type}] {req.description}",
        "details": {"new_risk": meta["classification"]}
    })
    
    save_data()
    return {"score": score, "classification": meta["classification"]}

@app.post("/access")
def access(req: AccessRequest):
    if req.data_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    meta = datasets[req.data_id]
    if req.is_anomalous:
        meta["unusual_access"] += 1
    meta["last_updated"] = datetime.now(timezone.utc).isoformat()
    
    score = trust_engine.calculate_score(meta["source"], meta["transform_count"], meta["unusual_access"])
    meta["trust_score"] = score
    meta["classification"] = trust_engine.classify_trust(score)
    
    trust_history[req.data_id].append({"timestamp": datetime.now(timezone.utc).isoformat(), "score": score})
    
    blockchain.add_transaction({
        "data_id": req.data_id,
        "source_name": meta["name"],
        "source_type": meta["source"],
        "operation": OperationType.ACCESS,
        "trust_score": score,
        "details": {"accessor": req.accessor, "anomaly": req.is_anomalous}
    })
    
    save_data()
    return {"score": score, "classification": meta["classification"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
