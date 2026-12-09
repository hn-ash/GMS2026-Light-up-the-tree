import base64
from fastapi import HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, StrictBool

class ManualRequest(BaseModel):
    pattern: int = Field(ge=0, le=4, strict=True)

class LiveRequest(BaseModel):
    enabled: StrictBool

class FrameRequest(BaseModel):
    image: str = Field(min_length=1, max_length=3_000_000)

class CaptureRequest(BaseModel):
    label: str
    split: str
    session: str = Field(min_length=1, max_length=64)

def register_routes(ui, runtime):
    def guard(action):
        try:
            return action()
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(409, str(exc)) from exc

    def camera_frame(body: FrameRequest):
        def push():
            try:
                jpeg = base64.b64decode(body.image, validate=True)
            except Exception as exc:
                raise ValueError('Camera image was not valid base64.') from exc
            runtime.camera.push(jpeg)
            return {'ok': True}
        return guard(push)

    def manual(body: ManualRequest):
        return guard(lambda: runtime.set_manual(body.pattern))

    def live(body: LiveRequest):
        return guard(lambda: runtime.set_live(body.enabled))

    def capture(body: CaptureRequest):
        return guard(lambda: runtime.capture(body.label, body.split, body.session))

    def frame():
        return Response(guard(runtime.jpeg), media_type='image/jpeg', headers={'Cache-Control':'no-store'})

    def download():
        return Response(runtime.dataset_zip(), media_type='application/zip',
                        headers={'Content-Disposition':'attachment; filename=tree-gesture-photos.zip',
                                 'Cache-Control':'no-store'})

    ui.expose_api('GET', '/api/status', runtime.status)
    ui.expose_api('GET', '/api/debug-log', runtime.debug_log)  # temporary
    ui.expose_api('GET', '/api/frame.jpg', frame)
    ui.expose_api('GET', '/api/dataset.zip', download)
    ui.expose_api('POST', '/api/camera', camera_frame)
    ui.expose_api('POST', '/api/manual', manual)
    ui.expose_api('POST', '/api/live', live)
    ui.expose_api('POST', '/api/capture', capture)
