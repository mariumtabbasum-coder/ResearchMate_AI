from google import genai
from google.genai import types

class AIService:
    def __init__(self, config):
        self.config = config
        self.client = genai.Client(api_key=config["GEMINI_API_KEY"]) if config["GEMINI_API_KEY"] else None

    def require_client(self):
        if not self.client:
            raise RuntimeError("Gemini API key is missing. Add GEMINI_API_KEY to your .env file.")
        return self.client

    def generate(self, prompt, system=None):
        client = self.require_client()
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        response = client.models.generate_content(
            model=self.config["GEMINI_MODEL"],
            contents=full_prompt
        )
        return response.text or "The model returned an empty response."

    def embed(self, text):
        client = self.require_client()
        result = client.models.embed_content(
            model=self.config["GEMINI_EMBEDDING_MODEL"],
            contents=text
        )
        return result.embeddings[0].values
