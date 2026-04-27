import os
import sys

SOCKETIO_ASYNC_MODE = 'threading'

try:
    import eventlet
    from eventlet.green import ssl as green_ssl
    if hasattr(green_ssl, 'wrap_socket') or (sys.version_info < (3, 12)):
        eventlet.monkey_patch()
        SOCKETIO_ASYNC_MODE = 'eventlet'
        print(f"[Config] Using eventlet async mode (Python {sys.version_info.major}.{sys.version_info.minor})")
    else:
        print(f"[Config] eventlet not compatible with Python {sys.version_info.major}.{sys.version_info.minor}, using threading mode")
except ImportError as e:
    print(f"[Config] eventlet not available ({e}), using threading mode")
except Exception as e:
    print(f"[Config] eventlet initialization failed ({e}), using threading mode")

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'pixel-art-secret-key-2024'
    CORS_HEADERS = 'Content-Type'
    SOCKETIO_ASYNC_MODE = SOCKETIO_ASYNC_MODE
    
    MAX_ROOMS = 100
    MAX_PLAYERS_PER_ROOM = 5
    SYNC_INTERVAL = 1
    
    DEFAULT_PIXEL_COLOR = '#e8e8e8'
    DEFAULT_PIXEL_SHAPE = 'rounded'
