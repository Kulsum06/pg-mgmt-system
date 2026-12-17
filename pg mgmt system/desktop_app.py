import webview
import threading
import sys
import os
import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from web_app import app

def start_server():
    # Run the Flask app on a local port, no reloader to avoid child processes in production
    app.run(host='127.0.0.1', port=8000, debug=False, use_reloader=False)

def on_closed():
    # Force kill the python process when the user closes the desktop window
    # This prevents the port 8000 from hanging in the background forever
    os._exit(0)

if __name__ == '__main__':
    # Start Flask server in a background daemon thread
    t = threading.Thread(target=start_server)
    t.daemon = True
    t.start()
    
    # Wait briefly for the server to spin up
    time.sleep(1.5)
    
    # Create the native app window
    window = webview.create_window('SATYA ELITE', 'http://127.0.0.1:8000', width=1280, height=800, min_size=(1024, 768))
    window.events.closed += on_closed
    webview.start()
