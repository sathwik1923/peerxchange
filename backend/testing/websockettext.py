# Token generation (in your auth service)
import jwt
import os
import datetime;
from datetime import timedelta

delta = timedelta(days=5)


JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"

def create_access_token(data: dict):
    payload = data.copy()
    payload.update({
        "exp": datetime.utcnow() + timedelta(minutes=60),
        "iat": datetime.utcnow()
    })
    
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token

print(create_access_token())