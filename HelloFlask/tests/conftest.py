import pytest
import bcrypt

from HelloFlask import create_app, TestConfig, db
from HelloFlask.models import User


# -------------------------
# App fixture
# -------------------------
@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


# -------------------------
# Client fixture
# -------------------------
@pytest.fixture
def client(app):
    return app.test_client()


# -------------------------
# Database session (isolated per test)
# -------------------------
@pytest.fixture
def db_session(app):
    with app.app_context():
        yield db.session
        db.session.remove()


# -------------------------
# Test user fixture
# -------------------------
@pytest.fixture
def test_users(db_session):
    hashed_pw = bcrypt.hashpw(
        "validPassword".encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    user1 = User(
        real_name="validName1",
        username="validUsername1",
        password=hashed_pw,
        is_admin=False
    )
    user2 = User(
        real_name="validName2",
        username="validUsername2",
        password=hashed_pw,
        is_admin=False
    )

    db_session.add_all([user1, user2])
    db_session.commit()

    return [user1, user2]


# -------------------------
# Logged-in client (optional)
# -------------------------
@pytest.fixture
def logged_in_client(client, test_users):
    client.post("/login", data={
        "name": "validName1",
        "password": "validPassword"
    })
    return client

