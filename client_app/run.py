import os

from client_app.app import create_app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.getenv(
            "CLIENT_HOST",
            "127.0.0.1"
        ),
        port=int(
            os.getenv("CLIENT_PORT", "5000")
        ),
        debug=False
    )