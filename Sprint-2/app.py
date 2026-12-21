from flask import Flask
from config import Config
from extensions import db, migrate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    from loyalty.api.member import member_bp
    from loyalty.api.earn import earn_bp
    from loyalty.api.redeem import redeem_bp
    from loyalty.api.reverse import reverse_bp
    from loyalty.api.ledger import ledger_bp
    from loyalty.api.coupons import coupon_bp
    from loyalty.api.campaigns import campaign_bp

    app.register_blueprint(member_bp)
    app.register_blueprint(earn_bp)
    app.register_blueprint(redeem_bp)
    app.register_blueprint(reverse_bp)
    app.register_blueprint(ledger_bp)
    app.register_blueprint(coupon_bp)
    app.register_blueprint(campaign_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)