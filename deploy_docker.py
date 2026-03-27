import os
from pathlib import Path

DOCKER_COMPOSE = """
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: crm_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:alpine
    ports:
      - "6379:6379"

  web_form:
    build: .
    command: uvicorn web_form:app --host 0.0.0.0 --port 8000
    ports:
      - "8000:8000"
    environment:
      - DB_URL=postgresql://user:pass@db:5432/crm_db
    depends_on:
      - db

  orchestrator:
    build: .
    command: python orchestrator.py
    environment:
      - VAULT_PATH=/app/AI_Employee_Vault
      - DB_URL=postgresql://user:pass@db:5432/crm_db
      - REASONING_ENGINE=gemini
    volumes:
      - ./AI_Employee_Vault:/app/AI_Employee_Vault
    depends_on:
      - db
      - redis

volumes:
  postgres_data:
"""

def setup_deployment():
    print("Generating Deployment Files...")
    
    # Write docker-compose.yaml
    Path("docker-compose.yaml").write_text(DOCKER_COMPOSE.strip())
    
    # Ensure requirements.txt exists for Docker build
    requirements = [
        "fastapi", "uvicorn", "jinja2", "python-multipart",
        "python-dotenv", "psycopg2-binary", "google-api-python-client",
        "google-auth-oauthlib", "playwright", "twilio", "pyyaml", "schedule"
    ]
    Path("requirements.txt").write_text("\n".join(requirements))

    print("\n--- Deployment Setup Complete ---")
    print("1. Build and Run Full Stack:")
    print("   docker-compose up --build -d")
    print("\n2. Check Logs:")
    print("   docker-compose logs -f orchestrator")
    print("\n3. Access Web Form:")
    print("   http://localhost:8000")

if __name__ == "__main__":
    setup_deployment()
