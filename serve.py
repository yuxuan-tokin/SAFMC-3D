"""Serve the viewer only on this computer, opening the browser after bind."""
import http.server as http
import webbrowser
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
class Viewer(http.SimpleHTTPRequestHandler):
    def send_head(self):
        file=Path(self.translate_path(self.path)).resolve()
        base=Path.cwd()
        if not file.is_relative_to(base) or (file!=base and
                file.relative_to(base).parts[0] not in ('node_modules','index.html','data','style.css','app.js','live')):
            return self.send_error(404)
        return super().send_head()
    def list_directory(self, path):
        self.send_error(404)
with http.ThreadingHTTPServer(('127.0.0.1',0),Viewer) as server:
    url=f'http://127.0.0.1:{server.server_port}/'
    print(url,flush=True)
    webbrowser.open(url)
    server.serve_forever()
