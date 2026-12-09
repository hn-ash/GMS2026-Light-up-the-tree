from pathlib import Path
import json

def main():
    from arduino.app_utils import App, Bridge
    from arduino.app_bricks.web_ui import WebUI
    from runtime import Runtime
    from routes import register_routes

    root = Path(__file__).resolve().parents[1]
    settings = json.loads((root/'settings.json').read_text())
    runtime = Runtime(root, settings, Bridge.call)
    ui = WebUI(assets_dir_path=str(root/'assets'))
    register_routes(ui, runtime)
    runtime.start()
    try:
        App.run()
    finally:
        runtime.stop()

if __name__ == '__main__':
    main()
