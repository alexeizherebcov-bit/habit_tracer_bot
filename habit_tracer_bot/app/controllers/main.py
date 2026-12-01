# backend (FastAPI)
from fastapi import FastAPI

from app.controllers import auth_routes, habit_routes, service_routes, user_routes

app = FastAPI(title="Чат-бот для трекинга привычек")

# подключаем роуты по кускам, так проще ориентироваться
app.include_router(auth_routes.router)
app.include_router(habit_routes.router)
app.include_router(user_routes.router)
app.include_router(service_routes.router)


@app.get("/health")
def check_health():
    # для docker/бота, чтобы понять что api жив
    return {"status": "ok"}
