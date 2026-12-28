from HelloFlask.models import *

# code 200: render_template code 302: redirect

def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_register_page(client):
    response = client.get("/register")
    assert response.status_code == 200


def test_register_new_user(client, db_session):
    response = client.post("/register", data={
        "username": "newUser",
        "password": "validPassword",
        "real_name": "New User"
    })

    assert response.status_code == 302
    assert "/matches" in response.headers["Location"]

    user = db_session.execute(
        select(User).where(User.username == "newUser")
    ).scalar_one_or_none()
    assert user is not None
    assert user.password is not None


def test_login_succesful(client, test_users):
    response = client.post("/login", data={
        "name": "validName1",
        "password": "validPassword"
    })

    assert response.status_code == 302
    assert "/matches" in response.headers["Location"]


def test_username_not_found(client):
    response = client.post("/login", data={
        "name": "invalidName",
        "password": "validPassword1"
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_password_wrong(client, test_users):
    response = client.post("/login", data={
        "name": "validName1",
        "password": "invalidPassword"
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_empty_name(client):
    response = client.post("/login", data={
        "name": "",
        "password": "validPassword1"
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_empty_password(client, test_users):
    response = client.post("/login", data={
        "name": "validName1",
        "password": ""
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_special_chars_name(client):
    response = client.post("/login", data={
        "name": "@👌",
        "password": "validPassword1"
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_special_chars_password(client, test_users):
    response = client.post("/login", data={
        "name": "validName1",
        "password": "👌"
    })

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]