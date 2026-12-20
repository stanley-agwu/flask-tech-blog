from datetime import UTC, datetime
from itsdangerous import BadData, URLSafeTimedSerializer as Serializer
from flask_login import UserMixin
from flask_tech_blog import db, login_manager, app

# How long a password-reset link stays valid.
RESET_TOKEN_MAX_AGE_SECONDS = 1800


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    password = db.Column(db.String(60), nullable=False)
    posts = db.relationship('Post', backref='author', lazy=True)

    def get_reset_token(self) -> str:
        s = Serializer(app.config['SECRET_KEY'])
        return s.dumps({'user_id': self.id})

    @staticmethod
    def verify_reset_token(token: str,
                           max_age: int = RESET_TOKEN_MAX_AGE_SECONDS) -> 'User | None':
        # The token only carries a signed timestamp: expiry is checked here, at load time.
        s = Serializer(app.config['SECRET_KEY'])
        try:
            user_id = s.loads(token, max_age=max_age)['user_id']
        except (BadData, KeyError, TypeError):
            # BadData covers tampered, malformed and expired (SignatureExpired) tokens.
            return None
        return db.session.get(User, user_id)

    def __repr__(self) -> str:
        return f"User('{self.username}', '{self.email}', '{self.image_file}')"


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(UTC))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self) -> str:
        return f"Post('{self.title}', '{self.date_created}')"


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    # Flask-Login expects None (not an exception) for an invalid id.
    try:
        return db.session.get(User, int(user_id))
    except ValueError:
        return None
