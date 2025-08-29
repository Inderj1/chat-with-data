from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/v1/chat/conversations")
async def get_conversations():
    return []

@app.get("/api/v1/chat/conversation/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str):
    return {
        "messages": [],
        "conversation_id": conversation_id
    }

@app.post("/api/v1/chat/message")
async def send_message(data: dict):
    import datetime
    return {
        "success": True,
        "conversation_id": "test-conversation-1",
        "message": {
            "role": "assistant",
            "content": f"I received your message: '{data.get('message', 'No message')}'. This is a mock response from the simple backend server.",
            "timestamp": datetime.datetime.now().isoformat()
        }
    }

@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    await websocket.accept()
    try:
        while True:
            # Keep the connection alive - just echo any received data
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket.close()

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)