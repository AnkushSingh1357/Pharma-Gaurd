from sqlalchemy import Column, Integer, String, Boolean
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String) # 'Patient', 'HCP', 'Admin'
    medical_license_number = Column(String, nullable=True)
    is_verified_hcp = Column(Boolean, default=False)
