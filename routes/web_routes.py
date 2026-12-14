from flask import Blueprint, render_template, current_app, request, redirect, url_for, flash
from services.storage_service import Storage
web = Blueprint("web", __name__)

PAGES = {
    "overview": ("Overview", "Your research command center.", "dashboard"),
    "my_research": ("My Research", "Organize projects and research collections.", "research"),
    "documents": ("Document Library", "Browse, preview and manage your research documents.", "documents"),
    "upload": ("Upload Documents", "Add PDF, DOCX and TXT research files.", "upload"),
    "search": ("Semantic Search", "Search your library by meaning, not just keywords.", "search"),
    "chat": ("Research Chat", "Ask questions and get evidence-grounded answers.", "chat"),
    "summaries": ("Research Summaries", "Generate structured summaries from your sources.", "summaries"),
    "findings": ("Key Findings", "Explore extracted findings and research insights.", "findings"),
    "comparison": ("Document Comparison", "Compare research papers and identify differences.", "comparison"),
    "actions": ("AI Action Center", "Run guided research tools with your source material.", "actions"),
    "insights": ("Research Insights", "Understand your research activity and library.", "insights"),
    "reports": ("Report Generator", "Create and export research reports.", "reports"),
    "history": ("Chat History", "Return to your previous research conversations.", "history"),
    "saved": ("Saved Research", "Keep useful answers and research notes together.", "saved"),
    "settings": ("Settings", "Configure your local ResearchMate workspace.", "settings")
}

@web.route("/")
def home():
    return redirect(url_for("web.page", page="overview"))

@web.route("/<page>")
def page(page):
    if page not in PAGES:
        return render_template("errors/404.html"), 404
    title, subtitle, template = PAGES[page]
    data = current_app.config["DATA_DIR"]
    docs = Storage.all(data, "documents")
    chats = Storage.all(data, "chats")
    reports = Storage.all(data, "reports")
    findings = Storage.all(data, "findings")
    messages = Storage.all(data, "messages")
    saved_items = Storage.all(data, "saved")
    titles_updated = False
    for chat in chats:
        oldest_message = next((message for message in reversed(messages)
                               if message.get("chat_id") == chat.get("id")), None)
        question = oldest_message.get("question", "") if oldest_message else ""
        if question and chat.get("title") == question[:55] and chat.get("title") != question:
            chat["title"] = question
            titles_updated = True
    if titles_updated:
        Storage.save_all(data, "chats", chats)
    active_chat = next((chat for chat in chats if chat.get("active")), None)
    active_chat_messages = list(reversed([message for message in messages if active_chat and message.get("chat_id") == active_chat.get("id")]))
    return render_template(f"pages/{template}.html", page=page, title=title, subtitle=subtitle,
        documents=docs, chats=chats, reports=reports, findings=findings, messages=messages,
        saved_items=saved_items, active_chat_messages=active_chat_messages,
        total_docs=len(docs), total_chats=len(chats), total_reports=len(reports), total_findings=len(findings))

@web.app_errorhandler(413)
def too_large(error):
    flash("File is too large. Check the configured upload limit.", "error")
    return redirect(url_for("web.page", page="upload"))
