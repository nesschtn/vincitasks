from app import create_app

app = create_app()

if __name__ == "__main__":
    # Serveur de développement uniquement : local et sans débogueur.
    # En production, gunicorn sert l'application (voir le Dockerfile).
    app.run(host="127.0.0.1", port=8000, debug=False)
