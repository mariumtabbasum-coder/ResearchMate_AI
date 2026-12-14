from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import Config
from services.storage_service import Storage
from routes.api_routes import api
from routes.web_routes import web
from utils.errors import register_error_handlers

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    for folder in (app.config["DATA_DIR"], app.config["UPLOAD_DIR"], app.config["EXPORT_DIR"]):
        folder.mkdir(parents=True, exist_ok=True)
    Storage.ensure_files(app.config["DATA_DIR"])
    app.register_blueprint(web)
    app.register_blueprint(api, url_prefix="/api")
    register_error_handlers(app)
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
