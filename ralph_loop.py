import os
import sys
import time
import sqlite3
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# Configuration from Environment
VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
DB_URL = os.getenv("DB_URL", "sqlite:///crm.db").replace("sqlite:///", "")

def update_db_status(ticket_id, status):
    """Updates the ticket status in the modular CRM database."""
    try:
        db_path = DB_URL.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB ERROR]: {e}")

def run_ralph_loop(ticket_id, file_path, engine="gemini", completion_tag="<COMPLETE>", max_iters=10):
    """
    The 'Ralph Wiggum' reasoning loop. 
    Iteratively calls the LLM engine until the completion tag is found or max_iters reached.
    """
    # 1. Setup Logging
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = VAULT_PATH / "Logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"ralph_{ticket_id}_{timestamp}.log"
    
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger("ralph_loop")
    logger.info(f"Starting reasoning loop for Ticket: {ticket_id} using {engine}")

    # 2. Set Initial DB Status
    update_db_status(ticket_id, "in_progress")

    current_file = Path(file_path)
    
    for i in range(1, max_iters + 1):
        logger.info(f"Iteration {i}/{max_iters}")
        print(f"  > Ralph is thinking... (Iteration {i})")

        # 3. Call Engine CLI
        # Assumption: Engine CLI accepts a prompt or file and returns text via stdout
        # Example: gemini-cli "Process this file: path/to/file"
        prompt = f"Process the ticket {current_file.name} according to the Company Handbook. Create a plan and execute actions. If finished, output {completion_tag}."
        
        try:
            # Construct the command based on engine
            # This is adaptable; adjust command structure as needed for specific CLIs
            cmd = [engine, "ask", prompt] if engine == "gemini" else [engine, "--prompt", prompt]
            
            output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
            logger.info(f"Engine Output:\n{output}")

            # 4. Check for Completion
            done_path = VAULT_PATH / "Done" / current_file.name
            
            if completion_tag in output or done_path.exists():
                logger.info("Completion criteria met.")
                update_db_status(ticket_id, "done")
                print(f"  [SUCCESS] Ticket {ticket_id} processed.")
                return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Engine CLI Error: {e.output}")
            print(f"  [ERROR] Iteration {i} failed for engine {engine}")
        
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            break

        time.sleep(2) # Prevent rapid-fire API calls

    logger.warning("Max iterations reached without explicit completion.")
    return False

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python ralph_loop.py <ticket_id> <file_path> [engine]")
        sys.exit(1)

    t_id = sys.argv[1]
    f_path = sys.argv[2]
    eng = sys.argv[3] if len(sys.argv) > 3 else "gemini"

    run_ralph_loop(t_id, f_path, engine=eng)
