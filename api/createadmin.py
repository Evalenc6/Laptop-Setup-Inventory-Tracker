import os, sys
from dotenv import load_dotenv
from pathlib import Path
from getpass import getpass
from database import SessionLocal, engine
from sqlalchemy import select
from security import hash_admin_passwd
from models import Base, Admins
load_dotenv(Path(__file__).parent / "api.env")

def bootstrap_admin():
    admin_email = input("Admin email: ").strip().lower()
    admin_password = getpass("Admin password: ")
    
    if not admin_email or not admin_password:
        print("Error: FIRST_ADMIN_EMAIL and FIRST_ADMIN_PASSWORD must be set.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    
    with SessionLocal() as db:
        stmt = select(Admins).where(Admins.email == admin_email)
        existingAdmin = db.execute(stmt).scalar_one_or_none()
        
        if existingAdmin:
            print(f"Admin user '{admin_email}' already exists. Skipping.")
            return
        
        new_admin = Admins(
            first_name = "Local",
            last_name = "Test",
            email = admin_email,
            password_hash = hash_admin_passwd(admin_password) 
        )
        
        db.add(new_admin)
        db.commit()
        print(f"Successfully created admin: {admin_email}")
        
if __name__ == "__main__":
    bootstrap_admin()
