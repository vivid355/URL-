"""
搞清楚：表单请求 vs JSON 请求，后端代码怎么看出来

运行方式：
  python demo_body.py
"""
import uvicorn
from fastapi import FastAPI, Form
from pydantic import BaseModel


class UserCreate(BaseModel):
    username: str
    email: str
    age: int


app = FastAPI()


# ============================================================
# ① JSON 请求 — 普通接口（Content-Type: application/json）
# ============================================================
@app.post("/json-demo")
def json_demo(data: UserCreate):#直接把POST请求的JSON赋值给括号里的data，只接受UserCreate里有的数据类型
    """
    请求：
        POST /json-demo
        Content-Type: application/json

        {"username":"alice","email":"a@b.com","age":25}

    后端判断：代码里 data: UserCreate（Pydantic 类）→ 框架读 Content-Type
    """
    return {"msg": f"JSON → {data.username} / {data.email} / {data.age}"}


# ============================================================
# ② 表单请求 — Content-Type: application/x-www-form-urlencoded
# ============================================================
@app.post("/form-demo")
def form_demo(username: str = Form(), password: str = Form()):
    """
    请求：
        POST /form-demo
        Content-Type: application/x-www-form-urlencoded

        username=alice&password=123456

    后端判断：代码里 Form() → 框架读 Content-Type，发现是表单 → URL 解码

    什么时候用表单？
        → OAuth2 登录接口（Shortify 的 /auth/access-token）
        → 浏览器 <form> 标签默认格式
    """
    return {"msg": f"表单 → {username} 正在登录"}


# ============================================================
# ③ 同样的数据，JSON 写法和表单写法的对比
# ============================================================
class LoginJSON(BaseModel):
    username: str
    password: str


@app.post("/json-login")
def json_login(data: LoginJSON):
    """
    请求：
        POST /json-login
        Content-Type: application/json

        {"username":"alice","password":"123456"}

    跟前一个接口完全一样的数据，但格式不同，代码写法也不同。
    """
    return {"msg": f"JSON登录 → {data.username}"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)


# JSON 请求

# 前端：

# fetch("/api/v1/users/", {
#   method: "POST",
#   headers: { "Content-Type": "application/json" },
#   body: JSON.stringify({ username: "alice", email: "a@b.com", password: "123456" })
# })

# 后端：

# class UserCreate(BaseModel):
#     username: str
#     email: str
#     password: str

# @app.post("/api/v1/users/")
# def create_user(data: UserCreate):      # ← Pydantic 类
#     ...

# ────────────────────────────────────────────────────────────

# 表单请求

# 前端：

# const form = new URLSearchParams()
# form.append("username", "alice")
# form.append("password", "123456")

# fetch("/api/v1/auth/access-token", {
#   method: "POST",
#   headers: { "Content-Type": "application/x-www-form-urlencoded" },
#   body: form
# })

# 后端：

# @app.post("/api/v1/auth/access-token")
# def login(username: str = Form(), password: str = Form()):  # ← Form()
#     ...