from web3 import Web3
import json, os
from dotenv import load_dotenv

load_dotenv()

RPC_URL = os.getenv("RPC_URL")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")

# Connect to blockchain
w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    print(f"⚠️ Warning: Web3 not connected to {RPC_URL}")
    # Create a mock connection for graceful degradation
    w3 = None

# Load ABI
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
abi_path = os.path.join(BASE_DIR, "AuditABI.json")

with open(abi_path) as f:
    abi = json.load(f)

contract = w3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_ADDRESS),
    abi=abi
)

# =====================================
# RECORD HASH
# =====================================
def record_hash(private_key, hash_hex, event_type=1, note=""):
    """Record hash on blockchain with proper error handling"""
    if w3 is None:
        raise Exception("Web3 not connected - running in offline mode")
    
    try:
        account = w3.eth.account.from_key(private_key)
        sender = account.address

        nonce = w3.eth.get_transaction_count(sender)

        txn = contract.functions.record(
            Web3.to_bytes(hexstr=hash_hex),
            event_type,
            note
        ).build_transaction({
            "from": sender,
            "nonce": nonce,
            "gas": 300000,
            "gasPrice": w3.to_wei("2", "gwei"),
        })

        signed_txn = w3.eth.account.sign_transaction(txn, private_key)
        tx_hash = w3.eth.send_raw_transaction(signed_txn.rawTransaction)

        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

        return receipt
    except Exception as e:
        print(f"❌ Blockchain recording failed: {str(e)}")
        raise


# =====================================
# GET EVENTS
# =====================================
def get_events_for_hash(hash_hex):
    """Get events for a specific hash with error handling"""
    if w3 is None:
        return []
    
    try:
        events = contract.events.Recorded().get_logs()

        result = []
        for e in events:
            if e['args']['hash'].hex() == hash_hex:
                result.append({
                    "block": e['blockNumber'],
                    "tx": e['transactionHash'].hex(),
                    "note": e['args']['note'],
                    "eventType": e['args']['eventType'],
                    "timestamp": e['args']['timestamp']
                })

        return result
    except Exception as e:
        print(f"⚠️ Error getting events: {str(e)}")
        return []