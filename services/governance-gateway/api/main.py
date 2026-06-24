from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
import sys
import os

# Ensure the app package is accessible
base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from api import models
from api.database import engine, get_db
from api.auth import get_password_hash, verify_password, create_access_token, get_current_user
from app.services.orchestrator import GatewayOrchestrator
from app.schemas.gateway import GatewayAnswerRequest

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Governance Gateway API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Orchestrator globally
orchestrator = GatewayOrchestrator()

class UserCreate(BaseModel):
    email: str
    password: str
    role: str # "Patient" or "HCP"
    medical_license_number: str | None = None

class UserLogin(BaseModel):
    email: str
    password: str

class ChatRequest(BaseModel):
    question: str
    max_sources: int = 3
    session_id: str | None = None

@app.post("/api/auth/register")
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = get_password_hash(user.password)
    new_user = models.User(
        email=user.email,
        hashed_password=hashed_password,
        role=user.role,
        medical_license_number=user.medical_license_number,
        is_verified_hcp=False # Always false on registration, requires admin approval
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully"}

@app.post("/api/auth/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": db_user.email})
    return {"access_token": access_token, "token_type": "bearer", "role": db_user.role, "is_verified_hcp": db_user.is_verified_hcp}

@app.get("/api/auth/me")
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return {
        "email": current_user.email,
        "role": current_user.role,
        "is_verified_hcp": current_user.is_verified_hcp,
        "medical_license_number": current_user.medical_license_number
    }

@app.post("/api/chat/ask")
def ask_gateway(chat: ChatRequest, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json
    
    session_id = chat.session_id
    if not session_id:
        import uuid
        session_id = str(uuid.uuid4())
        
    chat_session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not chat_session:
        chat_session = models.ChatSession(
            id=session_id,
            user_id=current_user.id,
            title=chat.question[:30] + ("..." if len(chat.question) > 30 else "")
        )
        db.add(chat_session)
        db.commit()
    
    if chat_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")
        
    user_msg = models.ChatMessage(session_id=session_id, type='user', text=chat.question)
    db.add(user_msg)
    db.commit()

    # Build the strict User Role string to pass to the Gateway
    auth_role = "test_user"
    if current_user.role.lower() == "hcp" and current_user.is_verified_hcp:
        auth_role = "verified_hcp"
    elif current_user.role.lower() == "admin":
        auth_role = "verified_hcp admin"
        
    payload = GatewayAnswerRequest(
        question=chat.question,
        user_role=auth_role,
        audience=current_user.role,
        geography="EU",
        therapy_area="NSCLC",
        max_sources=chat.max_sources,
        policy_profile="mi_standard"
    )
    
    response = orchestrator.answer(payload)
    response_data = response.model_dump()
    
    ai_msg = models.ChatMessage(session_id=session_id, type='ai', response_json=json.dumps(response_data))
    db.add(ai_msg)
    db.commit()
    
    return response_data

@app.get("/api/chat/sessions")
def get_chat_sessions(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json
    sessions = db.query(models.ChatSession).filter(models.ChatSession.user_id == current_user.id).order_by(models.ChatSession.created_at.desc()).all()
    
    result = []
    for s in sessions:
        history = []
        for msg in sorted(s.messages, key=lambda m: m.id):
            if msg.type == 'user':
                history.append({"type": "user", "text": msg.text, "id": msg.id})
            elif msg.type == 'ai':
                try:
                    resp = json.loads(msg.response_json) if msg.response_json else None
                except:
                    resp = None
                history.append({"type": "ai", "response": resp, "id": msg.id})
            elif msg.type == 'error':
                history.append({"type": "error", "text": msg.text, "id": msg.id})
                
        result.append({
            "id": s.id,
            "title": s.title,
            "history": history
        })
    return result

@app.delete("/api/chat/sessions/{session_id}")
def delete_chat_session(session_id: str, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    chat_session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id, models.ChatSession.user_id == current_user.id).first()
    if not chat_session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(chat_session)
    db.commit()
    return {"message": "Session deleted"}

# --- ADMIN ROUTES ---
@app.get("/api/admin/pending")
def get_pending_hcps(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role.lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    pending = db.query(models.User).filter(models.User.role == "HCP", models.User.is_verified_hcp == False).all()
    return [{"id": u.id, "email": u.email, "license": u.medical_license_number} for u in pending]

@app.post("/api/admin/approve/{user_id}")
def approve_hcp(user_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role.lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    user_to_approve = db.query(models.User).filter(models.User.id == user_id).first()
    if not user_to_approve:
        raise HTTPException(status_code=404, detail="User not found")
    user_to_approve.is_verified_hcp = True
    db.commit()
    return {"message": f"HCP {user_to_approve.email} approved successfully"}
