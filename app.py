import asyncio, json, sys, subprocess, os, tempfile, signal
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

root = Path(__file__).resolve().parent
app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
slots = asyncio.Semaphore(2)


@app.post("/api")
async def process(request: Request):
    if request.headers.get("content-type") != "application/json":
        raise HTTPException(415)
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 6_000_000:
            raise HTTPException(413)
    async with slots:
        with tempfile.TemporaryDirectory() as d:
            Path(d, "input.json").write_bytes(data)
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                str(root / "engine.py"),
                cwd=d,
                start_new_session=os.name != "nt",
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                async with asyncio.timeout(120):
                    while proc.returncode is None:
                        if await request.is_disconnected():
                            raise HTTPException(499)
                        await asyncio.sleep(0.15)
            except TimeoutError:
                raise HTTPException(504, "Operation timed out")
            finally:
                if proc.returncode is None:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"])
                    else:
                        os.killpg(proc.pid, signal.SIGKILL)
                    await proc.wait()
            result = Path(d, "result.json")
            if not result.exists():
                raise HTTPException(
                    422, "Engine failed. Check the board and installed tools."
                )
            return json.loads(result.read_bytes())


app.mount("/examples", StaticFiles(directory=root / "examples"))
app.mount("/", StaticFiles(directory=root / "dist", html=True, check_dir=False))
