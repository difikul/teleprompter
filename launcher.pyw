import http.server
import threading
import webbrowser
import socket
import os
import sys
import tkinter as tk

# PyInstaller --noconsole sets sys.stderr/stdout to None on Windows.
# SimpleHTTPRequestHandler.log_message writes to stderr, which crashes the handler.
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w')
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w')


class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress all logging — no console to write to


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def get_base_dir():
    # PyInstaller extracts bundled files to sys._MEIPASS temp dir
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))


port = get_free_port()
os.chdir(get_base_dir())

server = http.server.HTTPServer(('127.0.0.1', port), SilentHandler)
threading.Thread(target=server.serve_forever, daemon=True).start()
webbrowser.open(f'http://localhost:{port}/teleprompter.html')

# Minimal tkinter control window
root = tk.Tk()
root.title('Teleprompter')
root.geometry('280x90')
root.resizable(False, False)

tk.Label(root, text=f'Server bezi na portu {port}', font=('Segoe UI', 10)).pack(pady=(15, 5))
tk.Button(root, text='Ukoncit', command=root.destroy, width=12).pack(pady=5)

root.protocol('WM_DELETE_WINDOW', root.destroy)
root.mainloop()
server.shutdown()
