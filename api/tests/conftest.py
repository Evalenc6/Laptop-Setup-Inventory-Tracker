from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
import pytest
from database import Base, get_db
from main import app
import models
from security import hash_admin_passwd

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine)
#Email: TestAdmin123@gmail.com, Pass:admin 
jwt: str
raw_refresh: str
project_api_key: str
#Device:
deviceSerial: str

@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    def override_get_db():
        db=TestingSession()
        try:
            yield db
        finally:
            db.close()
        
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    
@pytest.fixture
def admin_login(client):
    db = TestingSession()
    upperEmail = "testadmin@example.com".upper()
    db.add(models.Admins(first_name="Test", last_name="Admin",
                         email=upperEmail,
                         password_hash=hash_admin_passwd("adminadmin")))
    db.commit()
    db.close()
    r = client.post("/login", json={"email": "testadmin@example.com", "password": "adminadmin"})

    assert r.status_code == 200
    return r.json()          # {"jwt": "...", "raw_refresh": "..."}

@pytest.fixture
def admin_headers(admin_login):
    return {"Authorization": f"Bearer {admin_login['jwt']}"}


@pytest.fixture
def project_post(client, admin_headers):
    r = client.post("/projects", json={"name": "Library"}, headers=admin_headers)
    assert r.status_code == 201
    return r.json()

@pytest.fixture
def db_session(client):
    db = TestingSession()
    yield db
    db.close()