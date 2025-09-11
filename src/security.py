import re
import time
import logging
import threading
import validators
from functools import wraps
from collections import defaultdict
from urllib.parse import urlparse, parse_qs

# It's good practice for modules to configure their own logger
logger = logging.getLogger(__name__)

class SecurityValidator:
    """Handles validation of inputs like URLs."""
    @staticmethod
    def validate_youtube_url(url: str) -> bool:
        if not url or not validators.url(url):
            return False
        parsed = urlparse(url)
        if parsed.netloc not in ['www.youtube.com', 'youtube.com', 'youtu.be', 'm.youtube.com']:
            return False
        video_id = None
        if parsed.netloc == 'youtu.be':
            video_id = parsed.path[1:]
        else:
            video_id = parse_qs(parsed.query).get('v', [None])[0]

        return video_id is not None and len(video_id) == 11

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Cleans a string to be a valid filename."""
        return re.sub(r'[<>:"/\\|?*]', '_', filename)[:100].strip()

class RateLimiter:
    """A simple thread-safe rate limiter."""
    def __init__(self):
        self.rate_data = defaultdict(lambda: {'count': 0, 'window_start': time.time()})
        self.lock = threading.Lock()

    def check(self, service: str, limit: int, window: int = 60):
        """Checks if a request for a service is within the limit."""
        with self.lock:
            current_time = time.time()
            data = self.rate_data[service]
            if current_time - data['window_start'] >= window:
                data['count'] = 0
                data['window_start'] = current_time

            if data['count'] >= limit:
                wait_time = window - (current_time - data['window_start'])
                logger.warning(f"Rate limit for {service} hit. Waiting {wait_time:.1f}s")
                time.sleep(wait_time)
                self.check(service, limit, window)  # Re-check after sleeping

            data['count'] += 1

# Global instance for the decorator to use
rate_limiter = RateLimiter()

def rate_limited(service: str, limit: int):
    """Decorator to apply rate limiting to a function."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            rate_limiter.check(service, limit)
            return func(*args, **kwargs)
        return wrapper
    return decorator
