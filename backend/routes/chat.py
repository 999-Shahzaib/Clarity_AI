from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from models.database import get_db, Conversation, User
from services.ai_service import get_ai_response, get_clarity_score, get_action_plan, get_daily_quote, detect_intent
from routes.auth import get_current_user
from datetime import datetime
import json

router = APIRouter()

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: list[Message]
    conversation_id: int | None = None

class ActionPlanRequest(BaseModel):
    conversation_id: int

@router.get("/quote")
async def daily_quote():
    return {"quote": get_daily_quote()}

@router.post("/chat")
async def chat(
    req: ChatRequest,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    token = authorization.replace("Bearer ", "") if authorization else None
    user = get_current_user(token, db) if token else None

    if user and not user.is_premium and user.sessions_used >= 10:
        raise HTTPException(status_code=403, detail="Free limit reached. Upgrade to premium.")

    conversation = [{"role": m.role, "content": m.content} for m in req.messages]

    # Detect intent from first message
    intent = detect_intent(req.messages[-1].content) if req.messages else "GENERAL"
    response = get_ai_response(conversation)

    # Parse roadmap if present
    roadmap = None
    if "ROADMAP_START" in response and "ROADMAP_END" in response:
        roadmap = parse_roadmap(response)

    if user:
        if req.conversation_id:
            conv = db.query(Conversation).filter(
                Conversation.id == req.conversation_id,
                Conversation.user_id == user.id
            ).first()
            if conv:
                msgs = json.loads(conv.messages)
                msgs.append({"role": "user", "content": req.messages[-1].content})
                msgs.append({"role": "assistant", "content": response})
                conv.messages = json.dumps(msgs)
                conv.updated_at = datetime.utcnow()
                if len(msgs) >= 5 and len(msgs) % 5 == 0:
                    conv.clarity_score = get_clarity_score(msgs)
                db.commit()
                db.refresh(conv)
                return {"response": response, "clarity_score": conv.clarity_score,
                        "conversation_id": conv.id, "intent": intent, "roadmap": roadmap}
        else:
            first_msg = req.messages[0].content[:50] + "..." if len(req.messages[0].content) > 50 else req.messages[0].content
            msgs = [
                {"role": req.messages[-1].role, "content": req.messages[-1].content},
                {"role": "assistant", "content": response}
            ]
            conv = Conversation(user_id=user.id, title=first_msg, messages=json.dumps(msgs))
            db.add(conv)
            user.sessions_used += 1
            db.commit()
            db.refresh(conv)
            return {"response": response, "clarity_score": 0,
                    "conversation_id": conv.id, "intent": intent, "roadmap": roadmap}

    return {"response": response, "clarity_score": 0,
            "conversation_id": None, "intent": intent, "roadmap": roadmap}

@router.get("/conversations")
async def get_conversations(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    token = authorization.replace("Bearer ", "") if authorization else None
    user = get_current_user(token, db) if token else None
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    convs = db.query(Conversation).filter(
        Conversation.user_id == user.id
    ).order_by(Conversation.updated_at.desc()).all()
    return [{"id": c.id, "title": c.title, "clarity_score": c.clarity_score,
             "updated_at": str(c.updated_at)} for c in convs]

@router.post("/action-plan")
async def action_plan(
    req: ActionPlanRequest,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    token = authorization.replace("Bearer ", "") if authorization else None
    user = get_current_user(token, db) if token else None
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conv = db.query(Conversation).filter(
        Conversation.id == req.conversation_id,
        Conversation.user_id == user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = json.loads(conv.messages)
    plan = get_action_plan(msgs)
    return {"action_plan": plan}

def parse_roadmap(text: str) -> dict:
    try:
        start = text.index("ROADMAP_START") + len("ROADMAP_START")
        end = text.index("ROADMAP_END")
        block = text[start:end].strip()
        lines = [l.strip() for l in block.split('\n') if l.strip()]
        roadmap = {"title": "", "phases": []}
        for line in lines:
            if line.startswith("TITLE:"):
                roadmap["title"] = line.replace("TITLE:", "").strip()
            elif line.startswith("PHASE_"):
                parts = line.split(":", 1)[1].strip().split("|")
                if len(parts) >= 3:
                    roadmap["phases"].append({
                        "name": parts[0].strip(),
                        "duration": parts[1].strip(),
                        "actions": [a.strip() for a in parts[2].split(";")]
                    })
        return roadmap
    except:
        return None