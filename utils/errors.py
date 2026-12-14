from flask import jsonify, render_template

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        if app.request_class:
            return render_template("errors/404.html"), 404
    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html"), 500
