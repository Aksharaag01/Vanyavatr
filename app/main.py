"""Vaanyavtar backend. Run: uvicorn app.main:app --host 127.0.0.1 --port 8000"""
import asyncio
import json
import time

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect

from .config import Config
from .pipeline.asr import Recognizer, WhisperRecognizer
from .pipeline.gesture_planner import GestureLibrary
from .pipeline.runner import Pipeline
from .pipeline.segmenter import Segmenter
from .pipeline.translate import ArgosTranslator
from .schemas import TextRequest, Transcript

MAX_FRAME = 64_000  # 2 s of 16 kHz PCM16


def create_app(config: Config | None = None, recognizer: Recognizer | None = None) -> FastAPI:
    config = config or Config()
    recognizer = recognizer or WhisperRecognizer(config.whisper_model, config.whisper_device)
    pipeline = Pipeline(GestureLibrary(), ArgosTranslator())
    app = FastAPI(title="Vaanyavtar AI backend", version="0.1.0")
    busy = asyncio.Semaphore(1)  # one speech inference at a time

    def origin_ok(origin: str | None) -> bool:
        # Stops ordinary web pages from using the local server.
        if config.allowed_origins:
            return origin in config.allowed_origins
        return origin is None or origin.startswith("chrome-extension://")

    @app.get("/health")
    def health():
        return {"status": "ok", "asr_model": config.whisper_model, "signs": len(pipeline.library.by_gloss)}

    @app.post("/v1/text")
    def text(req: TextRequest, request: Request):
        if not origin_ok(request.headers.get("origin")):
            raise HTTPException(403, "origin not allowed")
        t = Transcript(text=req.text, language="hi" if any("\u0900" <= c <= "\u097f" for c in req.text) else "en")
        return pipeline.run(t, int(time.time() * 1000), req.caption_language, req.validated_only,
                            demo_mode=req.demo_mode)

    @app.websocket("/v1/stream")
    async def stream(ws: WebSocket):
        if not origin_ok(ws.headers.get("origin")):
            await ws.close(code=1008)
            return
        await ws.accept()
        opts = {"input_language": None, "caption_language": "en", "validated_only": False, "demo_mode": False}
        seg, uid = Segmenter(), 0
        queue: asyncio.Queue = asyncio.Queue(maxsize=4)

        async def worker():
            while True:
                segment, number = await queue.get()
                started = time.perf_counter()
                try:
                    async with busy:
                        t = await asyncio.to_thread(recognizer.transcribe, segment.audio,
                                                    opts["input_language"], segment.final)
                except Exception as e:  # model missing, download failed, etc.
                    await ws.send_json({"type": "error", "message": f"Speech recognition failed: {e}"})
                    continue
                if t is None:
                    continue
                asr_ms = round((time.perf_counter() - started) * 1000, 1)
                if not segment.final:
                    await ws.send_json({"type": "partial", "text": t.text, "language": t.language})
                    continue
                try:
                    for r in pipeline.run(t, number, opts["caption_language"], opts["validated_only"], {"asr": asr_ms},
                                          opts["demo_mode"]):
                        await ws.send_json(r.model_dump())
                except Exception as e:  # keep the session alive if one utterance fails
                    await ws.send_json({"type": "error", "message": f"Processing failed: {e}"})

        task = asyncio.create_task(worker())
        try:
            await ws.send_json({"type": "ready"})
            while True:
                msg = await ws.receive()
                if msg["type"] == "websocket.disconnect":
                    break
                if msg.get("text"):
                    try:
                        data = json.loads(msg["text"])
                    except ValueError:
                        continue
                    if isinstance(data, dict) and data.get("type") == "config":
                        lang = data.get("input_language")
                        opts["input_language"] = None if lang in (None, "auto") else str(lang)[:8]
                        opts["caption_language"] = str(data.get("caption_language", "en"))[:8]
                        opts["validated_only"] = bool(data.get("validated_only"))
                        opts["demo_mode"] = bool(data.get("demo_mode"))
                    continue
                frame = msg.get("bytes")
                if not frame or len(frame) > MAX_FRAME:
                    continue
                segment = seg.push(frame)
                if segment is None:
                    continue
                if segment.final:
                    uid += 1
                    if queue.full():  # fall behind gracefully and say so
                        queue.get_nowait()
                        await ws.send_json({"type": "error", "message": "Server is falling behind; some speech was skipped."})
                    queue.put_nowait((segment, uid))
                elif queue.empty() and not busy.locked():
                    queue.put_nowait((segment, uid + 1))
        except WebSocketDisconnect:
            pass
        finally:
            task.cancel()

    return app


app = create_app()
