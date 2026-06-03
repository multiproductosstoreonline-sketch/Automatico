import os, sys, json, asyncio, uuid, re, datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.responses import HTMLResponse
import uvicorn

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT = os.path.dirname(_THIS_DIR)
if _PROJECT not in sys.path:
    sys.path.insert(0, _PROJECT)

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
UPLOADS = os.path.join(_PROJECT, "data", "uploads")
os.makedirs(UPLOADS, exist_ok=True)

app = FastAPI(title="DenIA")

with open(os.path.join(TEMPLATES, "index.html"), encoding="utf-8") as f:
    INDEX_HTML = f.read()

import denia.knowledge_base as kb_mod
import denia.scraper as sc_mod
import denia.web.server_gen as gen_mod
import denia.tools as tl_mod

kb = kb_mod.KnowledgeBase()
scraper = sc_mod.WebScraper()
generator = gen_mod.ServerGenerator()
tools = tl_mod.ToolRegistry(kb)

sessions = {}


@app.get("/")
async def index():
    return HTMLResponse(content=INDEX_HTML)


@app.get("/api/stats")
async def stats():
    return kb.stats()


@app.get("/api/sources")
async def sources():
    return {"sources": kb.get_sources(), "topics": kb.get_topics()}


@app.post("/api/chat")
async def chat(message: str = Form(...), session_id: str = Form("default")):
    if session_id not in sessions:
        sessions[session_id] = []
    sessions[session_id].append({"role": "user", "content": message})

    results = kb.search(message, top_k=3)
    if results:
        answer = generator.answer_rag(message, results)
    else:
        ctx = sessions[session_id][-4:]
        answer = generator.generate_chat(ctx)

    sessions[session_id].append({"role": "assistant", "content": answer})
    if len(sessions[session_id]) > 50:
        sessions[session_id] = sessions[session_id][-50:]

    sources = [r["metadata"]["source"] for r in results[:2] if r.get("metadata", {}).get("source")]
    return {"response": answer, "sources": sources}


@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    sid = "sess_" + uuid.uuid4().hex[:6]
    sessions.setdefault(sid, [])
    try:
        while True:
            data = json.loads(await ws.receive_text())
            msg = data.get("message", "")
            sid = data.get("session_id", sid)
            sessions.setdefault(sid, [])

            sessions[sid].append({"role": "user", "content": msg})
            results = kb.search(msg, top_k=3)

            if results:
                async for chunk in generator.answer_rag_stream(msg, results):
                    await ws.send_text(json.dumps({"type": "chunk", "content": chunk}))
            else:
                resp = generator.generate_chat(sessions[sid][-4:])
                for i in range(0, len(resp), 25):
                    await ws.send_text(json.dumps({"type": "chunk", "content": resp[i:i+25]}))
                    await asyncio.sleep(0.01)

            sessions[sid].append({"role": "assistant", "content": resp if not results else ""})
            await ws.send_text(json.dumps({"type": "done"}))
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_text(json.dumps({"type": "error", "content": str(e)}))
        except Exception:
            pass


@app.post("/api/learn")
async def learn(topic: str = Form(...)):
    texts = scraper.learn_wikipedia(topic, depth=2)
    if not texts:
        similar = scraper._search_wiki(topic)
        if similar:
            texts = scraper.learn_wikipedia(similar[0], depth=2)
    if not texts:
        return {"success": False, "error": f"No hay info sobre '{topic}'"}

    docs, metas = [], []
    for url, text in texts.items():
        chunks = _chunk(text)
        docs.extend(chunks)
        metas.extend([{"source": url, "topic": topic}] * len(chunks))

    added = kb.add_texts(docs, metas) if docs else []
    return {"success": True, "message": f"Aprendí '{topic}': {len(added)} fragmentos", "count": len(added)}


@app.post("/api/search")
async def search(q: str = Form(...), k: int = Form(5)):
    return {"results": kb.search(q, top_k=k)}


@app.post("/api/save")
async def save(text: str = Form(...), source: str = Form("web")):
    kb.add_texts([text], [{"source": source}])
    return {"success": True, "count": kb.count()}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    content = await file.read()
    path = os.path.join(UPLOADS, file.filename)
    with open(path, "wb") as f:
        f.write(content)
    text = content.decode("utf-8", errors="ignore")
    chunks = _chunk(text)
    kb.add_texts(chunks, [{"source": file.filename}] * len(chunks))
    return {"success": True, "filename": file.filename, "size": len(content), "chunks": len(chunks)}


@app.post("/api/tool")
async def tool(name: str = Form(...), params: str = Form("{}")):
    try:
        args = json.loads(params)
    except json.JSONDecodeError:
        args = {}
    result = tools.execute(name, **args)
    return {"success": result.success, "output": str(result)[:5000], "error": result.error}


def _chunk(text, max_c=512):
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= max_c:
        return [text] if len(text) > 50 else []
    sents = re.split(r'(?<=[.!?])\s+', text)
    chunks, cur = [], ""
    for s in sents:
        if len(cur) + len(s) < max_c:
            cur += s + " "
        else:
            if cur.strip() and len(cur.strip()) > 50:
                chunks.append(cur.strip())
            cur = s + " "
    if cur.strip() and len(cur.strip()) > 50:
        chunks.append(cur.strip())
    return chunks


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
