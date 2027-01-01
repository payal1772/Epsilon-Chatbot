"""Start the web app:  python app.py"""
from epsilon.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(port=5000)
