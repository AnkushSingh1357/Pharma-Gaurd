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
def ask_gateway(chat: ChatRequest, current_user: models.User = Depends(get_current_user)):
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
    return response.model_dump()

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
