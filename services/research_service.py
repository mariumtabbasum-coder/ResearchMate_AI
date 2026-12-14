from uuid import uuid4
from services.storage_service import Storage, now_iso

def start_chat(data_dir):
    chats = Storage.all(data_dir, "chats")
    for item in chats:
        item["active"] = False
    chat = {"id": str(uuid4()), "title": "New conversation", "created_at": now_iso(), "active": True}
    chats.insert(0, chat)
    Storage.save_all(data_dir, "chats", chats)
    return chat

def activate_chat(data_dir, chat_id):
    chats = Storage.all(data_dir, "chats")
    selected = next((item for item in chats if item.get("id") == chat_id), None)
    if selected is None:
        return None
    for item in chats:
        item["active"] = item.get("id") == chat_id
    Storage.save_all(data_dir, "chats", chats)
    return selected

def document_context(documents, selected_ids=None, max_chars=18000):
    selected = set(selected_ids or [])
    chosen = [d for d in documents if not selected or d["id"] in selected]
    parts, used = [], 0
    for doc in chosen:
        for chunk in doc.get("chunk_data", []):
            block = f"[Source: {doc['name']} | Page: {chunk['page']}]\n{chunk['text']}"
            if used + len(block) > max_chars:
                return "\n\n".join(parts)
            parts.append(block)
            used += len(block)
    return "\n\n".join(parts)

def make_citations(text, documents):
    citations = []
    for doc in documents:
        if doc["name"].lower() in text.lower():
            citations.append({"document": doc["name"], "page": 1})
    return citations

def save_chat(data_dir, question, answer, citations=None, mode="gemini"):
    chat_id = str(uuid4())
    chats = Storage.all(data_dir, "chats")
    chat = next((c for c in chats if c.get("active")), None)
    if not chat:
        chat = {"id": chat_id, "title": question, "created_at": now_iso(), "active": True}
        chats.insert(0, chat)
    elif chat.get("title") == "New conversation":
        chat["title"] = question
    for item in chats:
        item["active"] = item.get("id") == chat["id"]
    Storage.save_all(data_dir, "chats", chats)
    message = Storage.add(data_dir, "messages", {
        "id": str(uuid4()), "chat_id": chat["id"], "question": question,
        "answer": answer, "citations": citations or [], "mode": mode, "created_at": now_iso()
    })
    return chat, message
