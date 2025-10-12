from flask import Flask

def create_app():
    app = Flask(__name__)

    # Blueprint 登録
    from app.routes import bp as main_bp
    app.register_blueprint(main_bp)

    return app
