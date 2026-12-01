import time
import uuid
from flask import Flask, jsonify, request

from fake_service import FakeIFService

app = Flask(__name__)
service = FakeIFService()

SUCCESS_STATUS = "SUCCEEDED"      
CREATION_DELAY_SECONDS = 3        
transactions = {}
ifs = {}


@app.before_request
def require_header():
    if request.headers.get("X-Deployment-Type") != "IFAAS":
        return jsonify({"error": "missing X-Deployment-Type header"}), 400


def _status(tx):
    if time.time() - tx["created"] < CREATION_DELAY_SECONDS:
        return "PENDING"
    return SUCCESS_STATUS if tx["supported"] else "FAILED"


@app.route("/if", methods=["POST"])
def create_if():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    expression = (data.get("properties") or {}).get("expression")
    if not name or not expression:
        return jsonify({"error": "invalid request"}), 400

    transaction_id = f"FA-{uuid.uuid4()}"
    transactions[transaction_id] = {
        "created": time.time(),
        "name": name,
        "expression": expression,
        "supported": service.supports(expression),
        "box_id": str(uuid.uuid4()),
    }
    return jsonify({"status": "PENDING", "transactionId": transaction_id}), 202


@app.route("/transactions/<transaction_id>", methods=["GET"])
def get_transaction(transaction_id):
    tx = transactions.get(transaction_id)
    if tx is None:
        return jsonify({"error": "not found"}), 404

    status = _status(tx)
    body = {"transactionId": transaction_id, "status": status}
    if status == SUCCESS_STATUS:
        ifs[tx["box_id"]] = {"name": tx["name"], "expression": tx["expression"]}
        body["boxId"] = tx["box_id"]
    elif status == "FAILED":
        body["error"] = "INVALID_EXPRESSION"
        body["message"] = "expression is not supported"
    return jsonify(body), 200


@app.route("/if/<if_id>", methods=["GET"])
def get_if(if_id):
    item = ifs.get(if_id)
    if item is None:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "id": if_id,
        "name": item["name"],
        "properties": {"expression": item["expression"]},
        "url": {"if-execute": f"{request.host_url}if/{if_id}/execute"},
    }), 200


@app.route("/if/<if_id>/execute", methods=["POST"])
def execute_if(if_id):
    item = ifs.get(if_id)
    if item is None:
        return jsonify({"error": "not found"}), 404
    params = request.get_json(silent=True) or {}
    try:
        result = service.execute(item["expression"], params)
    except Exception:
        return jsonify({"error": "bad parameters"}), 400
    return jsonify({"result": result}), 200


if __name__ == "__main__":
    app.run(port=5001)