from flask import Blueprint, request, current_app, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from services.storage_service import Storage, now_iso
from services.document_service import save_upload
from services.ai_service import AIService
from services.vector_service import VectorService
from services.research_service import document_context, save_chat, start_chat, activate_chat
from services.action_service import run_action
from services.report_service import export_report
from pathlib import Path
from uuid import uuid4
import re

api = Blueprint("api", __name__)

def services():
    return AIService(current_app.config), VectorService(current_app.config)

def local_search(docs, query):
    terms = [term.lower() for term in query.split() if len(term) > 2]
    results = []
    for document in docs:
        for chunk in document.get("chunk_data", []):
            score = sum(chunk["text"].lower().count(term) for term in terms)
            if score:
                results.append({"score": score, "document": document["name"],
                                "page": chunk["page"], "text": chunk["text"]})
    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:8]

def local_evidence(question, documents, selected_ids=None, limit=3):
    selected = set(selected_ids or [])
    terms = [word.lower() for word in re.findall(r"[\w'-]+", question) if len(word) > 3]
    candidates = []
    for document in documents:
        if selected and document.get("id") not in selected:
            continue
        for chunk in document.get("chunk_data", []):
            text = chunk.get("text", "")
            score = sum(text.lower().count(term) for term in terms)
            if score or not terms:
                candidates.append((score, document, chunk))
    candidates.sort(key=lambda row: row[0], reverse=True)
    excerpts = candidates[:limit]
    if not excerpts:
        return "Gemini is temporarily unavailable, and no matching passages were found in the local document text. The question was saved to Chat History so you can retry it later."
    lines = ["Gemini is temporarily unavailable. These are local source excerpts, not an AI-generated analysis:"]
    for _, document, chunk in excerpts:
        text = " ".join(chunk.get("text", "").split())
        lines.append(f"\n**{document.get('name', 'Source document')} · Page {chunk.get('page', 1)}**\n{text[:900]}")
    return "\n".join(lines)

@api.get("/status")
def status():
    ai, vector = services()
    return jsonify({"gemini_configured": bool(ai.client), "pinecone_configured": vector.ready,
                    "pinecone_index": vector.index_name, "pinecone_error": vector.error,
                    "documents": len(Storage.all(current_app.config["DATA_DIR"], "documents"))})

@api.post("/upload")
def upload():
    try:
        item = save_upload(request.files.get("file"), current_app.config["UPLOAD_DIR"], current_app.config["DATA_DIR"])
        duplicate = item.pop("_duplicate", False)
        try:
            ai, vector = services()
        except Exception as exc:
            item["status"] = "Local only"
            docs = Storage.all(current_app.config["DATA_DIR"], "documents")
            for document in docs:
                if document["id"] == item["id"]:
                    document["status"] = item["status"]
            Storage.save_all(current_app.config["DATA_DIR"], "documents", docs)
            public_item = {k:v for k,v in item.items() if k not in ("page_text", "chunk_data", "content_hash")}
            return jsonify({"ok": True, "duplicate": duplicate, "document": public_item,
                            "warning": f"Saved to your local library, but an AI/vector service could not initialize: {exc}"})
        warning = None
        if ai.client and vector.ready:
            try:
                vectors = []
                for i, chunk in enumerate(item["chunk_data"]):
                    emb = ai.embed(chunk["text"])
                    vectors.append({"id": f'{item["id"]}_{i}', "values": emb,
                        "metadata": {"document_id": item["id"], "document_name": item["name"],
                                     "page": chunk["page"], "text": chunk["text"][:3500]}})
                vector.upsert(vectors)
                item["status"] = "Indexed"
            except Exception as exc:
                item["status"] = "Local only"
                warning = f"Saved to your local library, but Pinecone indexing failed: {exc}"
        elif ai.client and current_app.config.get("PINECONE_API_KEY"):
            item["status"] = "Local only"
            warning = f"Saved to your local library. Pinecone is unavailable: {vector.error or 'check the Pinecone index configuration.'}"

        if item["status"] != "Extracted":
            docs = Storage.all(current_app.config["DATA_DIR"], "documents")
            for d in docs:
                if d["id"] == item["id"]:
                    d["status"] = item["status"]
            Storage.save_all(current_app.config["DATA_DIR"], "documents", docs)
        public_item = {k:v for k,v in item.items() if k not in ("page_text", "chunk_data", "content_hash")}
        return jsonify({"ok": True, "duplicate": duplicate, "document": public_item, "warning": warning})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400

@api.delete("/documents/<doc_id>")
def delete_document(doc_id):
    data = current_app.config["DATA_DIR"]
    docs = Storage.all(data, "documents")
    doc = next((d for d in docs if d["id"] == doc_id), None)
    if not doc:
        return jsonify({"ok": False, "error": "Document not found."}), 404
    path = Path(current_app.config["UPLOAD_DIR"]) / doc["stored_name"]
    path.unlink(missing_ok=True)
    Storage.save_all(data, "documents", [d for d in docs if d["id"] != doc_id])
    return jsonify({"ok": True})

@api.post("/chats")
def create_chat():
    chat = start_chat(current_app.config["DATA_DIR"])
    return jsonify({"ok": True, "chat": chat})

@api.post("/chats/<chat_id>/open")
def open_chat(chat_id):
    chat = activate_chat(current_app.config["DATA_DIR"], chat_id)
    if chat is None:
        return jsonify({"ok": False, "error": "Conversation was not found."}), 404
    return jsonify({"ok": True, "chat": chat})

@api.delete("/chats/<chat_id>")
def delete_chat(chat_id):
    data = current_app.config["DATA_DIR"]
    chats = Storage.all(data, "chats")
    if not any(chat.get("id") == chat_id for chat in chats):
        return jsonify({"ok": False, "error": "Conversation was not found."}), 404
    remaining = [chat for chat in chats if chat.get("id") != chat_id]
    active_chat = next((chat for chat in remaining if chat.get("active")), remaining[0] if remaining else None)
    for chat in remaining:
        chat["active"] = chat is active_chat
    Storage.save_all(data, "chats", remaining)
    messages = Storage.all(data, "messages")
    Storage.save_all(data, "messages", [message for message in messages if message.get("chat_id") != chat_id])
    return jsonify({"ok": True, "active_chat_id": active_chat["id"] if active_chat else None})

@api.post("/chat")
def chat():
    body = request.get_json(silent=True) or {}
    question = (body.get("question") or "").strip()
    if not question:
        return jsonify({"ok": False, "error": "Write a question first."}), 400
    data = current_app.config["DATA_DIR"]
    docs = Storage.all(data, "documents")
    selected = body.get("document_ids") or []
    context = document_context(docs, selected)
    if not context:
        return jsonify({"ok": False, "error": "Upload at least one readable document before using Research Chat."}), 400
    warning = None
    mode = "gemini"
    try:
        ai, _ = services()
        answer = ai.generate(
            f"Question: {question}\n\nResearch sources:\n{context}\n\nAnswer using only the supplied sources. Cite source filename and page number for each important claim. If the sources do not contain the answer, say so clearly.",
            "You are ResearchMate AI, a careful research assistant. Do not invent facts, page numbers, papers or citations. Separate evidence from interpretation."
        )
    except Exception as e:
        answer = local_evidence(question, docs, selected)
        warning = "Gemini could not answer right now. Your question and the local evidence fallback were saved to Chat History."
        mode = "local_fallback"
    chat_obj, message = save_chat(data, question, answer, [], mode=mode)
    return jsonify({"ok": True, "answer": answer, "chat_id": chat_obj["id"], "message_id": message["id"],
                    "mode": mode, "warning": warning,
                    "citations_note": "Check the source names and page references in the generated answer."})

@api.post("/search")
def search():
    body = request.get_json(silent=True) or {}
    query = (body.get("query") or "").strip()
    if not query:
        return jsonify({"ok": False, "error": "Enter a search question."}), 400
    data = current_app.config["DATA_DIR"]
    docs = Storage.all(data, "documents")
    try:
        ai, vector = services()
        used_vector = False
        if vector.ready:
            try:
                matches = vector.search(ai.embed(query), top_k=8)
                if matches:
                    results = [{"score": round(float(m.score), 3), "document": m.metadata.get("document_name"),
                                "page": m.metadata.get("page"), "text": m.metadata.get("text")} for m in matches]
                    used_vector = True
                else:
                    results = local_search(docs, query)
            except Exception:
                results = local_search(docs, query)
        else:
            results = local_search(docs, query)
        return jsonify({"ok": True, "results": results,
                        "mode": "Pinecone semantic search" if used_vector else "Local keyword fallback"})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400

@api.post("/action")
def action():
    body = request.get_json(silent=True) or {}
    action_name = body.get("action")
    instruction = (body.get("instruction") or "").strip()
    data = current_app.config["DATA_DIR"]
    docs = Storage.all(data, "documents")
    context = document_context(docs, body.get("document_ids") or [])
    if not context:
        return jsonify({"ok": False, "error": "Upload documents before running research actions."}), 400
    mode = "gemini"
    warning = None
    try:
        ai, _ = services()
        result = run_action(ai, action_name, context, instruction)
    except Exception as e:
        result = local_evidence(instruction or str(action_name or "research"), docs, body.get("document_ids") or [])
        mode = "local_fallback"
        warning = "Gemini is unavailable; saved source excerpts are shown instead of generated analysis."

    Storage.add(data, "actions", {"id": str(uuid4()), "action": action_name,
                                   "instruction": instruction, "mode": mode, "created_at": now_iso()})
    finding = None
    if action_name == "findings":
        finding = {"id": str(uuid4()), "title": "Key findings", "content": result,
                   "source": "Key Findings", "mode": mode, "created_at": now_iso()}
        Storage.add(data, "findings", finding)
        Storage.add(data, "saved", {**finding, "type": "finding"})
    return jsonify({"ok": True, "result": result, "mode": mode,
                    "warning": warning, "finding": finding})

@api.post("/saved")
def save_research():
    body = request.get_json(silent=True) or {}
    title = (body.get("title") or "Saved research").strip()[:160]
    content = (body.get("content") or "").strip()
    if not content:
        return jsonify({"ok": False, "error": "There is no research content to save."}), 400
    item = {"id": str(uuid4()), "title": title, "content": content,
            "source": (body.get("source") or "Research Chat")[:80],
            "type": "research", "created_at": now_iso()}
    Storage.add(current_app.config["DATA_DIR"], "saved", item)
    return jsonify({"ok": True, "item": item})

@api.post("/saved/messages/<message_id>")
def save_chat_message(message_id):
    data = current_app.config["DATA_DIR"]
    message = next((item for item in Storage.all(data, "messages") if item.get("id") == message_id), None)
    if not message:
        return jsonify({"ok": False, "error": "Chat answer was not found."}), 404
    saved = Storage.all(data, "saved")
    existing = next((item for item in saved if item.get("message_id") == message_id), None)
    if existing:
        return jsonify({"ok": True, "item": existing, "already_saved": True})
    item = {"id": str(uuid4()), "title": message.get("question", "Saved chat answer")[:160],
            "content": message.get("answer", ""), "source": "Research Chat",
            "type": "chat-answer", "message_id": message_id, "created_at": now_iso()}
    Storage.add(data, "saved", item)
    return jsonify({"ok": True, "item": item})

@api.delete("/saved/<saved_id>")
def delete_saved(saved_id):
    data = current_app.config["DATA_DIR"]
    items = Storage.all(data, "saved")
    if not any(item.get("id") == saved_id for item in items):
        return jsonify({"ok": False, "error": "Saved research was not found."}), 404
    Storage.save_all(data, "saved", [item for item in items if item.get("id") != saved_id])
    return jsonify({"ok": True})

@api.post("/reports")
def create_report():
    body = request.get_json(silent=True) or {}
    title = (body.get("title") or "Research Report").strip()
    content = (body.get("content") or "").strip()
    fmt = body.get("format", "pdf")
    if not content:
        return jsonify({"ok": False, "error": "Generate or paste report content first."}), 400
    if fmt not in ("pdf", "docx"):
        return jsonify({"ok": False, "error": "Choose PDF or DOCX."}), 400
    try:
        record = export_report(title, content, current_app.config["EXPORT_DIR"], current_app.config["DATA_DIR"], fmt)
        return jsonify({"ok": True, "report": record, "download_url": f'/api/exports/{record["filename"]}'})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400

@api.get("/exports/<path:filename>")
def download_export(filename):
    return send_from_directory(current_app.config["EXPORT_DIR"], filename, as_attachment=True)
