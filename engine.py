import os
import time
import subprocess
from config import config

class Engine:
    def process(self, context, prompt):
        raise NotImplementedError

class GeminiEngine(Engine):
    def process(self, context, prompt):
        # In a real scenario, this would use google.generativeai
        # For this hackathon scope, we simulate or use a simple shell call if the CLI is available,
        # or just a placeholder if no API key.
        # Let's try to use the python library if possible, otherwise mock.
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            return "Error: GOOGLE_API_KEY not found. Please set it in .env."

        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(f"{context}\n\n{prompt}")
            return response.text
        except ImportError:
            return "Error: google-generativeai not installed."
        except Exception as e:
            return f"Error calling Gemini: {e}"

class ClaudeEngine(Engine):
    def process(self, context, prompt):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            return "Error: ANTHROPIC_API_KEY not found."

        try:
            import anthropic
            client = anthropic.Anthropic(api_key=api_key)
            message = client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=1000,
                messages=[
                    {"role": "user", "content": f"{context}\n\n{prompt}"}
                ]
            )
            return message.content[0].text
        except ImportError:
            return "Error: anthropic library not installed."
        except Exception as e:
            return f"Error calling Claude: {e}"

def get_engine():
    engine_type = config.engine.lower()
    if engine_type == "claude":
        return ClaudeEngine()
    else:
        return GeminiEngine()
