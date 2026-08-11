import time
from collections import deque

from citywalk_app.config import CONFIG, logger


SESSIONS = {}

def new_session():
    """新建 session，返回 session_id（时间戳方式）"""
    sid = str(int(time.time() * 1000))
    SESSIONS[sid] = {"created_at": time.time(), "messages": deque(maxlen=50), "last_route": None}
    logger.info(f"[SESSION] 新建 session {sid}")
    return sid

def get_session(session_id):
    s = SESSIONS.get(session_id)
    if not s:
        return None
    if (time.time() - s["created_at"]) > CONFIG.get("SESSION_TTL_SEC", 3600*6):
        SESSIONS.pop(session_id, None)
        return None
    return s

def record_msg(session, role, content):
    session["messages"].append({"role": role, "content": content, "ts": int(time.time())})
