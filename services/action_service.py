from services.ai_service import AIService

def run_action(ai, action, context, instruction):
    prompts = {
        "outline": "Create a structured research outline using the supplied source material.",
        "questions": "Generate thoughtful research questions from the supplied source material.",
        "gaps": "Identify possible research gaps. Clearly distinguish evidence from hypotheses.",
        "findings": "Extract the most important findings with source names and page numbers.",
        "compare": "Compare the supplied research material. Organize similarities, differences and limitations.",
        "summary": "Create a concise executive summary of the supplied research material."
    }
    if action not in prompts:
        raise ValueError("Unknown research action.")
    return ai.generate(
        f"{prompts[action]}\n\nUser instruction: {instruction}\n\nSource material:\n{context}",
        "You are ResearchMate AI. Be accurate, evidence-led and transparent. Never invent citations or facts."
    )
