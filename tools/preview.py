"""Local dashboard preview with no hardware, camera capture or model simulation."""
import sys
from pathlib import Path
import tempfile
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
from runtime import Runtime
from routes import register_routes

class PreviewWeb:
    def __init__(self):
        self.app = FastAPI()
    def expose_api(self, method, path, function):
        self.app.add_api_route(path, function, methods=[method])

if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='tree-preview-') as data:
        runtime = Runtime(data, {'camera_device':'', 'model_file':'missing.eim'}, None)
        runtime.model_error = 'Local preview: connect UNO Q and add your trained Edge Impulse model.'
        web = PreviewWeb()
        register_routes(web, runtime)
        web.app.mount('/', StaticFiles(directory=ROOT/'assets', html=True), name='assets')
        uvicorn.run(web.app, host='127.0.0.1', port=8766)
