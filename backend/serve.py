import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "mesa.main:create_app",
        factory=True,
        host="127.0.0.1",
        port=int(os.getenv("MESA_PORT", "8093")),
        access_log=False,
    )
