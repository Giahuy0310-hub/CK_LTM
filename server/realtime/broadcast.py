from typing import Optional
from .client_manager import ClientManager


def send_json(conn, obj):
    import json
    try:
        raw = json.dumps(obj, ensure_ascii=False) + "\n"
        conn.sendall(raw.encode("utf-8"))
    except Exception:
        raise


def broadcast_event(event: dict, client_manager: ClientManager, exclude_client_id: Optional[str] = None):
    to_remove = []
    clients = client_manager.get_all_clients()
    
    for cid, info in list(clients.items()):
        if cid == exclude_client_id:
            continue
        try:
            send_json(info["conn"], event)
        except Exception:
            to_remove.append(cid)
    
    for cid in to_remove:
        client_manager.remove_client(cid)