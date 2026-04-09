import hashlib
import json
from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, timezone

class OperationType(str, Enum):
    INGEST = "ingest"
    UPDATE = "update"
    ACCESS = "access"
    GENESIS = "genesis"

class DataSource(str, Enum):
    GOVT = "Govt Dept"
    API = "API"
    CSV = "CSV"
    UNKNOWN = "Unknown/Vendor"
    SYSTEM = "System"

def get_utc_now():
    return datetime.now(timezone.utc)

class Transaction(BaseModel):
    index: int = 0
    data_id: str
    source_name: str
    source_type: DataSource
    operation: OperationType
    
    timestamp: datetime = Field(default_factory=get_utc_now)
    
    previous_hash: Optional[str] = None
    hash: Optional[str] = None
    
    trust_score: float = 0.0
    transformation_notes: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)

    def calculate_hash(self) -> str:
        # Exclude hash from hash calculation
        model_dict = self.model_dump(exclude={"hash"}, mode="json")
        block_string = json.dumps(model_dict, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

class Blockchain:
    def __init__(self):
        self.chain = []
        self.chain.append(self.create_genesis_block())

    def create_genesis_block(self) -> Transaction:
        genesis = Transaction(
            index=0,
            data_id="0",
            source_name="System Initializer",
            source_type=DataSource.SYSTEM,
            operation=OperationType.GENESIS,
            previous_hash="0",
            trust_score=100.0,
            details={"desc": "Blockchain initialized"}
        )
        genesis.hash = genesis.calculate_hash()
        return genesis

    def get_latest_block(self) -> Transaction:
        return self.chain[-1]

    def add_transaction(self, tx: dict) -> Transaction:
        previous_block = self.get_latest_block()
        
        # Build transaction object dynamically from dict to handle API inputs smoothly
        new_tx = Transaction(
            index=previous_block.index + 1,
            data_id=tx.get("data_id"),
            source_name=tx.get("source_name", "Unknown Source"),
            source_type=tx.get("source_type", DataSource.UNKNOWN),
            operation=tx.get("operation", OperationType.UPDATE),
            trust_score=tx.get("trust_score", 0.0),
            transformation_notes=tx.get("transformation_notes"),
            details=tx.get("details", {}),
            previous_hash=previous_block.hash
        )
        
        new_tx.hash = new_tx.calculate_hash()
        self.chain.append(new_tx)
        return new_tx
    
    def get_history(self, data_id: str = None):
        if data_id:
            return [b for b in self.chain if b.data_id == data_id]
        return self.chain

    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            current_tx = self.chain[i]
            previous_tx = self.chain[i-1]
            if current_tx.hash != current_tx.calculate_hash():
                return False
            if current_tx.previous_hash != previous_tx.hash:
                return False
        return True
