from api.database import SessionLocal, engine
from api import models
from api.auth import get_password_hash

models.Base.metadata.create_all(bind=engine)

db = SessionLocal()
existing_admin = db.query(models.User).filter(models.User.email == "admin@pharmaguard.com").first()

if not existing_admin:
    hashed_password = get_password_hash("adminpassword")
    new_admin = models.User(
        email="admin@pharmaguard.com",
        hashed_password=hashed_password,
        role="Admin",
        is_verified_hcp=True
    )
    db.add(new_admin)
    db.commit()
    print("Admin created successfully.")
else:
    print("Admin already exists.")
db.close()
