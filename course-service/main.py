import uvicorn


if __name__ == "__main__":
    uvicorn.run("src.main:app", log_config="log-config.yaml")
