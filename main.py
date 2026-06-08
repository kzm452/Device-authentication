import json
import threading
import time
import base64
from datetime import datetime as dt

from flask import Flask, jsonify, request

from web3 import Web3
from Crypto.PublicKey import ECC, RSA
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from contract_handler import ContractHandler
import crypto_utils

app = Flask(__name__)

# in-memory queue
MESSAGE_QUEUE = {}

# init handler
try:
    contract_handler = ContractHandler()
    print("ContractHandler initialized successfully.")
except Exception as e:
    print(f"Fatal error: ContractHandler initialization failed - {e}")
    contract_handler = None


# ---------- helper ----------

def normalize_pubkey_to_fields(pubkey_any):
    if isinstance(pubkey_any, (bytes, bytearray)):
        try:
            s = pubkey_any.decode("utf-8")
            if ("BEGIN PUBLIC KEY" in s) or ("BEGIN EC PUBLIC KEY" in s):
                return {"pubKeyPem": s, "pubKeyHex": None, "Format": "PEM"}
        except Exception:
            pass
        return {"pubKeyPem": None, "pubKeyHex": pubkey_any.hex(), "Format": "HEX"}

    if isinstance(pubkey_any, str):
        s = pubkey_any.strip()
        if ("BEGIN PUBLIC KEY" in s) or ("BEGIN EC PUBLIC KEY" in s):
            return {"pubKeyPem": s, "pubKeyHex": None, "Format": "PEM"}
        ls = s.lower()
        if (len(ls) % 2 == 0) and all(c in "0123456789abcdef" for c in ls):
            return {"pubKeyPem": None, "pubKeyHex": ls, "Format": "HEX"}
        return {"pubKeyPem": str(pubkey_any), "pubKeyHex": None, "Format": "PEM"}

    raise ValueError("Unsupported pubkey format")


def pubkey_from_fields(pk_fields):
    data_pem = pk_fields.get("pubKeyPem")
    data_hex = pk_fields.get("pubKeyHex")

    if data_pem:
        # 1) ECC → RSA 順に試す
        try:
            return ECC.import_key(data_pem)
        except Exception:
            try:
                return RSA.import_key(data_pem)
            except Exception:
                # 2) ダメなら cryptography で読む
                return load_pem_public_key(data_pem.encode("utf-8"))

    if data_hex:
        raw = bytes.fromhex(data_hex)
        try:
            s = raw.decode("utf-8")
            try:
                return ECC.import_key(s)
            except Exception:
                try:
                    return RSA.import_key(s)
                except Exception:
                    return load_pem_public_key(s.encode("utf-8"))
        except UnicodeDecodeError:
            raise ValueError("DER raw is not supported here (use PEM)")

    raise ValueError("pubKey fields missing")

def _canonical_bytes(obj_dict):
    return json.dumps(obj_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")


# ---------- error ----------

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


# ---------- GET ----------

@app.route("/getChallenge", methods=["GET"])
def handle_get_challenge():
    device_id = request.args.get("deviceId")
    if not device_id:
        return jsonify({"error": "deviceId query parameter is required"}), 400

    try:
        device_id_hash = Web3.keccak(text=device_id)
        nonce = contract_handler.contract.functions.nonces(device_id_hash).call()
        challenge = f"Authenticate by signing this message with nonce: {nonce}"
        return jsonify({"deviceId": device_id, "challenge": challenge}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/getDevice", methods=["GET"])
def handle_get_device():
    device_id = request.args.get("deviceId")
    if not device_id:
        return jsonify({"error": "deviceId query parameter is required"}), 400

    if not contract_handler or not contract_handler.contract:
        return jsonify({"error": "Smart contract not ready"}), 500

    try:
        device_id_hash = Web3.keccak(text=device_id)
        info = contract_handler.get_device(device_id_hash)

        pubkey_from_contract = info.get("pubkey") or info.get("pubKey")
        pk_fields = normalize_pubkey_to_fields(pubkey_from_contract)

        current_nonce = contract_handler.contract.functions.nonces(device_id_hash).call()

        try:
            ts = int(info.get("registeredAt", 0))
            iso = f"{dt.utcfromtimestamp(ts).isoformat()}Z"
        except Exception:
            iso = None

        resp = {
            "deviceId": device_id,
            "deviceIdHashHex": device_id_hash.hex(),
            "groupId": info.get("groupId"),
            "registeredAt": info.get("registeredAt"),
            "registeredAtIso": iso,
            "managingEdgeNode": info.get("managingEdgeNode"),
            "nonce": int(current_nonce),
            "pubKeyFormat": pk_fields.get("Format", "UNKNOWN"),
            "pubKeyPem": pk_fields.get("pubKeyPem"),
            "pubKeyHex": pk_fields.get("pubKeyHex"),
        }
        return jsonify(resp), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/pullMessages", methods=["GET"])
def handle_pull_messages():
    device_id = request.args.get("deviceId")
    if not device_id:
        return jsonify({"error": "deviceId query parameter is required"}), 400

    msgs = MESSAGE_QUEUE.get(device_id, [])
    MESSAGE_QUEUE[device_id] = []
    return jsonify({"deviceId": device_id, "messages": msgs}), 200


# ---------- POST ----------

@app.route("/registerDevice", methods=["POST"])
def handle_register_device():
    data = request.json
    print(f"\n[registerDevice] Request received: {data}")

    device_id = data.get("deviceId")
    group_id = data.get("groupId")
    device_public_key_pem = data.get("publicKeyPem")

    if not all([device_id, group_id, device_public_key_pem]):
        return jsonify({"error": "Missing required fields"}), 400

    if not contract_handler or not contract_handler.contract:
        return jsonify({"error": "Smart contract not ready"}), 500

    try:
        device_id_hash = Web3.keccak(text=device_id)
        pub_key_bytes = device_public_key_pem.encode("utf-8")

        start = time.time()
        receipt = contract_handler.register_device(device_id_hash, pub_key_bytes, group_id)
        elapsed = time.time() - start

        response_data = {
            "status": "success",
            "deviceId": device_id,
            "transactionHash": receipt.transactionHash.hex(),
            "elapsedTime": f"{elapsed:.3f}s"
        }
        return jsonify(response_data), 200

    except Exception as e:
        print(f"X Device registration error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/authenticateDevice", methods=["POST"])
def handle_authenticate_device():
    data = request.json
    print(f"\n[authenticateDevice] Request received: {data}")

    device_id = data.get("deviceId")
    challenge = data.get("challenge")
    signature_hex = (data.get("signature") or "").strip()

    if not all([device_id, challenge, signature_hex]):
        return jsonify({"error": "Missing required fields"}), 400

    if not contract_handler or not contract_handler.contract:
        return jsonify({"error": "Smart contract not ready"}), 500

    try:
        device_id_hash = Web3.keccak(text=device_id)
        device_info = contract_handler.get_device(device_id_hash)
        pubkey_any = device_info.get("pubkey") or device_info.get("pubKey")
        if pubkey_any is None:
            raise ValueError("pubKey missing in device record")

        pk_fields = normalize_pubkey_to_fields(pubkey_any)
        if pk_fields.get("pubKeyPem"):
            pub_for_verify = pk_fields["pubKeyPem"]
        elif pk_fields.get("pubKeyHex"):
            pub_for_verify = bytes.fromhex(pk_fields["pubKeyHex"])
        else:
            raise ValueError("Unsupported pubkey fields")

        signature = bytes.fromhex(signature_hex)
        msg_bytes = challenge.encode("utf-8")

        is_valid = crypto_utils.verify_signature_any(pub_for_verify, msg_bytes, signature)
        if not is_valid:
            return jsonify({"error": "Invalid signature"}), 401

        # nonce +1 した値を送る
        try:
            current_nonce = contract_handler.contract.functions.nonces(device_id_hash).call()
            new_nonce = int(current_nonce) + 1
        except Exception as e:
            new_nonce = None
            print(f"[WARN] Could not read nonce for async update: {e}")

        # トランザクションを投げる
        if new_nonce is not None:
            threading.Thread(
                target=lambda: contract_handler.verify_and_update_nonce_no_wait(device_id_hash, new_nonce),
                daemon=True
            ).start()

        return jsonify({
            "status": "success",
            "message": "Authentication successful",
            "nonceUpdate": "async",
            "updateNonce": int(new_nonce) if new_nonce is not None else None
        }), 200

    except Exception as e:
        print(f"X Authentication error: {repr(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/createAssociation", methods=["POST"])
def handle_create_association():
    data = request.json
    print(f"\n[createAssociation] Request received: {data}")
    dev1 = data.get("device1")
    dev2 = data.get("device2")

    if not all([dev1, dev2]):
        return jsonify({"error": "Missing device IDs"}), 400

    try:
        dev1_hash = Web3.keccak(text=dev1)
        dev2_hash = Web3.keccak(text=dev2)
        receipt = contract_handler.create_association(dev1_hash, dev2_hash)
        return jsonify({
            "status": "success",
            "device1": dev1,
            "device2": dev2,
            "txHash": receipt.transactionHash.hex()
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/verifyAssociation", methods=["POST"])
def handle_verify_association():
    data = request.json
    print(f"\n[verifyAssociation] Request received: {data}")
    dev1 = data.get("device1")
    dev2 = data.get("device2")

    if not all([dev1, dev2]):
        return jsonify({"error": "Missing device IDs"}), 400

    try:
        dev1_hash = Web3.keccak(text=dev1)
        dev2_hash = Web3.keccak(text=dev2)
        result = contract_handler.verify_association(dev1_hash, dev2_hash)
        return jsonify({
            "status": "success",
            "device1": dev1,
            "device2": dev2,
            "associated": result
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/sendData", methods=["POST"])
def handle_send_data():
    data = request.json
    print(f"\n[sendData] request...: {data}")

    required = ["from", "to", "nonceCounter", "epkPem", "nonce", "tag", "ciphertext", "signature"]
    if not all(k in data for k in required):
        return jsonify({"error": "Missing fields", "required": required}), 400

    sender = data["from"]
    receiver = data["to"]
    nonce_counter = data["nonceCounter"]

    # 1. association
    try:
        sender_hash = Web3.keccak(text=sender)
        receiver_hash = Web3.keccak(text=receiver)
        if not contract_handler.verify_association(sender_hash, receiver_hash):
            return jsonify({"error": "Association not found"}), 403
    except Exception as e:
        return jsonify({"error": f"Association check failed: {e}"}), 500

    # 2. リプレイ対策
    try:
        receipt = contract_handler.verify_and_update_nonce(sender_hash, int(nonce_counter))
        print(f"O Nonce OK (tx: {receipt.transactionHash.hex()})")
    except Exception as e:
        print(f"X Nonce verification failed: {e}")
        return jsonify({"error": "Replay attack or invalid nonce"}), 409

    # 3～5
    try:
        base64.b64decode(data["nonce"], validate=True)
        base64.b64decode(data["tag"], validate=True)
        base64.b64decode(data["ciphertext"], validate=True)
    except Exception as e:
        return jsonify({"error": f"Invalid base64: {e}"}), 400

    try:
        sender_info = contract_handler.get_device(sender_hash)
        pk_fields = normalize_pubkey_to_fields(sender_info.get("pubkey"))
        sender_pub = pubkey_from_fields(pk_fields)

        header = {
            "from": sender,
            "to": receiver,
            "nonceCounter": nonce_counter,
            "epkPem": data["epkPem"],
            "nonce": data["nonce"],
            "tag": data["tag"],
            "ciphertext": data["ciphertext"],
        }
        header_bytes = _canonical_bytes(header)

        crypto_utils.verify_signature(sender_pub, header_bytes, bytes.fromhex(data["signature"]))
    except Exception as e:
        return jsonify({"error": f"Invalid signature: {e}"}), 401

    MESSAGE_QUEUE.setdefault(receiver, []).append(data)
    qsize = len(MESSAGE_QUEUE.get(receiver, []))
    return jsonify({
        "status": "queued",
        "to": receiver,
        "queueSize": qsize
    }), 200


if __name__ == '__main__':
    if not contract_handler or not contract_handler.contract:
        print("ContractHandler is not initialized or contract is not loaded. Please check config.json")
    else:
        print("Starting Flask server on port 8000...")
        app.run(host='0.0.0.0', port=8000, debug=False, threaded=True)