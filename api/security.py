from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials
from fastapi import HTTPException, Depends, status

from sqlalchemy.orm import Session
from database import get_db
import models

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


from dotenv import load_dotenv
from pathlib import Path
import hmac, hashlib, secrets, os
from datetime import datetime, timezone, timedelta
from typing import Annotated

import jwt

ph = PasswordHasher()
load_dotenv(Path(__file__).parent / "api.env")
SERVER_PEPPER = os.getenv("API_KEY_PEPPER")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SERVER_PEPPER:
    raise RuntimeError("API_KEY_PEPPER missing")
elif not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY missing")

#Headers
bearer_scheme = HTTPBearer()
project_api_key_header = APIKeyHeader(name="Project-API-Key")
refresh_token_header = APIKeyHeader(name="Refresh-Token")



def gen_key() -> str:
    apiKey= secrets.token_urlsafe(32)
    return apiKey

#Generate API Key with a pepper
def hash_api_key(rawAPIKey: str) -> str:
    
    return hmac.new(
        key=SERVER_PEPPER.encode(),
        msg=rawAPIKey.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

#Generate Refresh Token with pepper
def hash_refresh_token(rawRefresh: str) ->str:
    return hmac.new(
        key=JWT_SECRET_KEY.encode(),
        msg=rawRefresh.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

def hash_admin_passwd(password: str) -> str:
    password_hash = ph.hash(password)
    return password_hash

def genAdminJWT(userID: str, role:str = "admin") -> str:
    now = datetime.now(timezone.utc)
    payload ={
        "sub": str(userID),
        "role": role,
        "iat": now,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60)
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm="HS256")
    return token

def genExpiredJWT(userID: str, role:str = "admin") -> str:
    now = datetime.now(timezone.utc)
    payload ={
        "sub": str(userID),
        "role": role,
        "iat": now,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=1)
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm="HS256")
    return token

#Changing this to JWT check is better since its everywhere in script
def verify_admin_jwt(creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)]):
    #jwt.decode will check if its expired or invalid signature 
    try:
        decodedJWT = jwt.decode(creds.credentials, JWT_SECRET_KEY, algorithms=["HS256"])
        return int(decodedJWT.get("sub"))
    except jwt.InvalidTokenError as e:
        print("JWT Error:", repr(e))
        raise HTTPException(status_code=401, detail="Invalid Token")
     
def verify_project_key(apiKey: Annotated[str, Depends(project_api_key_header)], db:Session = Depends(get_db)) -> int:
    hashAPIKey = hash_api_key(apiKey)
    project = db.query(models.Project).filter(hashAPIKey == models.Project.api_key_hash).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )
        
    return project.id

#Verifies admin password
def verify_admin_password(password_hash: str, password: str) -> bool:
    try:
        return ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    
    