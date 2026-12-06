from fastapi import FastAPI

app = FastAPI(
    title="Project Bridge",
    description="Live project inspection platform",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Project Bridge is running!",
        "status": "online"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}
