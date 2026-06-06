from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer
from jose import jwt

app = FastAPI()
SECRET_KEY = "my-secret-key"

# 这个对象的作用：从请求 Header 中提取 "Authorization: Bearer xxx" 里的 xxx
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


# ======== 登录接口：返回 token =========
@app.post("/login")
def login(username: str, password: str):
    # 假设验证通过，签发 token
    token = jwt.encode({"sub": username}, SECRET_KEY, algorithm="HS256")
    return {"access_token": token}


# ========== 受保护接口：需要 token 才能访问 ==========
@app.get("/me")
def get_me(token: str = Depends(oauth2_scheme)):
    # FastAPI 自动做了这些事：
    # 1. 从请求 Header 找 "Authorization: Bearer eyJhbG..."
    # 2. 提取出 "eyJhbG..." 这个字符串
    # 3. 注入到 token 参数里
    # 如果没带 Header，直接返回 401

    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    return {"user": payload["sub"]}
