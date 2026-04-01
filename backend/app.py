# backend/app.py

from flask import Flask, request, jsonify
from flask_cors import CORS
import hashlib, json, os, subprocess, sys, uuid
from dotenv import load_dotenv
from blockchain import record_hash, get_events_for_hash
from predict import predict_profile

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Base directory (backend/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Data directory
DATA_DIR = os.path.join(BASE_DIR, "data", "blobs")
os.makedirs(DATA_DIR, exist_ok=True)

# Config
PRIVATE_KEY = os.getenv("ISSUER_PRIVATE_KEY")

def compute_sha256_hex(data_bytes):
    return hashlib.sha256(data_bytes).hexdigest()

# ============================
# ISSUE PROFILE
# ============================
@app.route("/issue", methods=["POST"])
def issue():
    payload = request.get_json()

    # Validate input
    if not payload or not isinstance(payload, dict):
        return jsonify({"error": "invalid payload"}), 400

    # 1. ML Prediction
    try:
        label, score, top_features = predict_profile(payload)
    except Exception as e:
        return jsonify({
            "error": "ML prediction failed",
            "detail": str(e)
        }), 500

    # 2. Save JSON blob
    uid = str(uuid.uuid4())
    filename = os.path.join(DATA_DIR, f"{uid}.json")

    blob_data = {
        "profile": payload,
        "prediction": {
            "label": label,
            "score": float(score),
            "top_features": top_features
        }
    }

    # IMPORTANT: consistent JSON → same hash
    with open(filename, "w") as f:
        json.dump(blob_data, f, separators=(',', ':'), sort_keys=True)

    # 3. Compute hash
    with open(filename, "rb") as f:
        data = f.read()

    hash_hex = compute_sha256_hex(data)
    bytes32_hex = "0x" + hash_hex

    # 4. Record on blockchain (safe mode)
    tx_hash = None
    status = "saved_offchain_only"
    blockchain_error = None
    
    try:
        receipt = record_hash(
            PRIVATE_KEY,
            hash_hex,
            event_type=1,
            note=f"Issue:{uid}"
        )
        tx_hash = receipt.transactionHash.hex()
        status = "recorded"
        print(f"✅ Successfully recorded on blockchain: {tx_hash}")
    except Exception as e:
        blockchain_error = str(e)
        print(f"⚠️ Blockchain recording failed: {blockchain_error}")
        status = "saved_offchain_only"

    response_data = {
        "id": uid,
        "hash": bytes32_hex,
        "prediction": {
            "label": label,
            "score": float(score),
            "top_features": top_features
        },
        "tx": tx_hash,
        "status": status
    }
    
    if blockchain_error:
        response_data["blockchain_error"] = blockchain_error
    
    return jsonify(response_data)


# ============================
# VERIFY PROFILE
# ============================
@app.route("/verify", methods=["POST"])
def verify():
    data = request.get_json()

    if not data or "id" not in data:
        return jsonify({"error": "provide id"}), 400

    uid = data["id"]
    path = os.path.join(DATA_DIR, f"{uid}.json")

    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404

    with open(path, "rb") as f:
        blob = f.read()

    recomputed_hash_hex = hashlib.sha256(blob).hexdigest()
    recomputed_bytes32_hex = "0x" + recomputed_hash_hex

    try:
        events = get_events_for_hash(recomputed_hash_hex)
        on_chain = len(events) > 0
    except Exception:
        events = []
        on_chain = False

    return jsonify({
        "id": uid,
        "hash": recomputed_bytes32_hex,
        "on_chain": on_chain,
        "events": events,
        "status": "verified" if on_chain else "not_found_on_chain"
    })


# ============================
# GET EVENTS BY HASH
# ============================
@app.route("/events/<hash_hex>", methods=["GET"])
def events_by_hash(hash_hex):
    clean_hash = hash_hex.replace("0x", "")

    try:
        events = get_events_for_hash(clean_hash)
        return jsonify({
            "hash": "0x" + clean_hash,
            "events": events,
            "count": len(events)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================
# TRAIN MODEL (DEV ONLY)
# ============================
@app.route("/train", methods=["POST"])
def train():
    if os.getenv("FLASK_ENV") != "development":
        return jsonify({
            "error": "Training only available in development mode"
        }), 403

    try:
        result = subprocess.run(
            [sys.executable, "backend/train_model.py"],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.dirname(__file__))
        )

        if result.returncode != 0:
            return jsonify({
                "error": "Training failed",
                "detail": result.stderr
            }), 500

        # Parse output
        output_lines = result.stdout.split("\n")
        metrics = {}

        for line in output_lines:
            if "Train score:" in line:
                metrics["train_score"] = line.split(":")[1].strip()
            elif "Test score:" in line:
                metrics["test_score"] = line.split(":")[1].strip()
            elif "Model saved" in line:
                metrics["model_saved"] = True

        return jsonify({
            "status": "success",
            "metrics": metrics,
            "message": "Model retrained successfully"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================
# TAMPER DEMO (DEV ONLY)
# ============================
@app.route("/tamper", methods=["POST"])
def tamper():
    """Simulate tampering by modifying profile data and showing hash mismatch"""
    if os.getenv("FLASK_ENV") != "development":
        return jsonify({
            "error": "Tamper demo only available in development mode"
        }), 403
    
    data = request.get_json()
    
    if not data or "id" not in data:
        return jsonify({"error": "provide id"}), 400
    
    uid = data["id"]
    path = os.path.join(DATA_DIR, f"{uid}.json")
    
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404
    
    # Read original data
    with open(path, "r") as f:
        blob_data = json.load(f)
    
    # Compute original hash
    with open(path, "rb") as f:
        original_blob = f.read()
    original_hash_hex = hashlib.sha256(original_blob).hexdigest()
    
    # Tamper with the data (modify followers)
    original_followers = blob_data["profile"].get("followers", 0)
    tampered_followers = original_followers + 750  # e.g., 250 -> 1000
    blob_data["profile"]["followers"] = tampered_followers
    
    # Save tampered version temporarily
    tampered_path = os.path.join(DATA_DIR, f"{uid}_tampered.json")
    with open(tampered_path, "w") as f:
        json.dump(blob_data, f, separators=(',', ':'), sort_keys=True)
    
    # Compute tampered hash
    with open(tampered_path, "rb") as f:
        tampered_blob = f.read()
    tampered_hash_hex = hashlib.sha256(tampered_blob).hexdigest()
    
    # Get blockchain events for original hash
    try:
        events = get_events_for_hash(original_hash_hex)
        on_chain = len(events) > 0
    except Exception:
        events = []
        on_chain = False
    
    return jsonify({
        "id": uid,
        "original_hash": "0x" + original_hash_hex,
        "tampered_hash": "0x" + tampered_hash_hex,
        "hash_mismatch": original_hash_hex != tampered_hash_hex,
        "on_chain": on_chain,
        "tampered_field": "followers",
        "original_value": original_followers,
        "tampered_value": tampered_followers,
        "events": events
    })


# ============================
# RUN SERVER
# ============================
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_ENV") == "development"

    print(f"🚀 Flask backend running on http://localhost:{port}")
    print(f"Environment: {os.getenv('FLASK_ENV', 'production')}")
    print(f"Debug mode: {debug}")

    app.run(host="0.0.0.0", port=port, debug=debug)