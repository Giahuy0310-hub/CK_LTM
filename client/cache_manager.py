import time


class CacheManager:
    def __init__(self):
        self._cache = {}
        self._timestamps = {}
        self.default_ttl = 30
        print("[CacheManager] ✅ Initialized")
    
    def get(self, key, default=None):
        if key not in self._cache:
            return default, False
        
        if key in self._timestamps:
            elapsed = time.time() - self._timestamps[key]
            if elapsed > self.default_ttl:
                print(f"[CacheManager] ⏰ Expired: {key} ({elapsed:.1f}s)")
                self.invalidate(key)
                return default, False
        
        print(f"[CacheManager] ✅ Hit: {key}")
        return self._cache[key], True
    
    def set(self, key, value):
        self._cache[key] = value
        self._timestamps[key] = time.time()
        print(f"[CacheManager] 💾 Set: {key}")
    
    def invalidate(self, key):
        if key in self._cache:
            del self._cache[key]
            if key in self._timestamps:
                del self._timestamps[key]
            print(f"[CacheManager] 🗑️ Invalidated: {key}")
    
    def invalidate_multiple(self, keys):
        for key in keys:
            self.invalidate(key)
    
    def clear(self):
        self._cache.clear()
        self._timestamps.clear()
        print("[CacheManager] 🗑️ Cleared all cache")
    
    def get_stats(self):
        return {
            'total_keys': len(self._cache),
            'keys': list(self._cache.keys())
        }


_cache_manager_instance = None


def get_cache_manager():
    global _cache_manager_instance
    if _cache_manager_instance is None:
        _cache_manager_instance = CacheManager()
    return _cache_manager_instance