from .logger_config import logger

def log_user_message(user_name: str, message: str):
    logger.info(f"[USER] {user_name}: {message}")

def log_agent_response(agent_type: str, message: str):
    logger.info(f"[AGENT-{agent_type.upper()}] {message}")
