from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address, default_limits=["300 per hour"])

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"
# "basic" keeps people logged in when their network or browser details change (Wi-Fi to mobile data, an
# in-app browser). "strong" logged them out AND threw away their "keep me logged in" cookie every time.
# Stolen-cookie risk is covered by HTTPS-only, HttpOnly cookies and by password changes ending all sessions.
login_manager.session_protection = "basic"
