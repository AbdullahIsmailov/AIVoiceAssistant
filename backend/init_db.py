import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.database import SessionLocal, engine
from backend.app import models, auth

models.Base.metadata.create_all(bind=engine)

db = SessionLocal()

try:
    if not db.query(models.User).filter(models.User.username == "client_user").first():
        hashed_password = auth.get_password_hash("client_password")
        user = models.User(username="client_user", email="client@example.com", hashed_password=hashed_password, role="user", is_active=True)
        db.add(user)
        db.commit()
        print("Test user created.")
    else:
        print("Test user already exists.")
except Exception as e:
    print(f"Error: {e}")
finally:
    db.close()
