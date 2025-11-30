import threading
import socket
from typing import Optional, Dict


class ClientManager:
    def __init__(self):
        self.clients = {}
        self.lock = threading.Lock()
    
    def add_client(self, client_id: str, conn: socket.socket, addr: tuple) -> None:
        with self.lock:
            self.clients[client_id] = {"conn": conn, "addr": addr}
    
    def remove_client(self, client_id: str) -> Optional[dict]:
        with self.lock:
            return self.clients.pop(client_id, None)
    
    def get_client(self, client_id: str) -> Optional[dict]:
        with self.lock:
            return self.clients.get(client_id)
    
    def get_all_clients(self) -> Dict:
        with self.lock:
            return dict(self.clients)