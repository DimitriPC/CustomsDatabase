from flask import Blueprint, render_template
from flask import render_template, url_for, redirect, request, session, flash, abort
from HelloFlask.extensions import db
from HelloFlask.models import User
from sqlalchemy import select
from flask_bcrypt import bcrypt
from flask_login import login_user, logout_user
import re



auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/', methods=["POST", "GET"])
@auth_bp.route('/login', methods=["POST", "GET"])
def login():
    if request.method == "POST":
        name = request.form.get("name")
        enteredPassword = request.form.get("password")

        if not check_word(name):
            flash("Veuillez utiliser des characteres valides pour le nom")
            return redirect(url_for('auth.login'))

        if not check_password(enteredPassword):
            flash("Veuillez utiliser des characteres valides pour le mdp")
            return redirect(url_for('auth.login'))

        stmt = select(User).where(User.real_name == name)
        user = db.session.scalars(stmt).first()

        # account does not exist
        if not user:
            flash("Ce compte n'existe pas. Le username ou le mot de passe pourrait etre errone")
            return redirect(url_for('auth.login'))

        # account exists but no password
        if not user.password:
            flash("Aucun mot de passe configure pour ce compte. Veuillez creer un compte")
            return redirect(url_for('auth.login'))

        # check password
        if bcrypt.checkpw(enteredPassword.encode("utf-8"), user.password.encode("utf-8")):
            if (user.username == 'Dimipc'):
                user.is_admin = True
            session["is_admin"] = user.is_admin
            login_user(user)
            next = request.args.get("next")
            return redirect(next or url_for('matches.matches'))

        flash("Le mot de passe est incorrect pour ce compte")
        return redirect(url_for('auth.login'))

    return render_template("login.html")

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"].encode("utf-8")
        real_name = request.form["real_name"]

        user = User.query.filter_by(username=username).first()

        # If user already exists
        if user:

            # If password already configured
            if user.password:
                flash("Ce compte existe deja. Veuillez vous connecter")
                return redirect(url_for('auth.login'))

            # User exists but no password yet
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password, salt)

            user.password = hashed.decode("utf-8")
            user.real_name = real_name
            db.session.commit()

            login_user(user)
            return redirect(url_for("matches.add_match"))

        # User does not exist → create new one
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password, salt).decode("utf-8")

        new_user = User(
            real_name=real_name,
            password=hashed,
            username=username
        )

        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        return redirect(url_for("matches.matches"))

    return render_template("register.html")

@auth_bp.route("/logout", methods=['GET', 'POST'])
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_-]{3,}$")


def validate_word(word_to_check: str):
    if not word_to_check:
        return False, "Username required"

    word_to_check = word_to_check.strip()

    # 1. length + allowed chars
    if not USERNAME_REGEX.match(word_to_check):
        return False, "3 chars min, letters/numbers/_ only"

    # 2. no leading/trailing underscore
    if word_to_check.startswith("_") or word_to_check.endswith("_"):
        return False, "Cannot start or end with '_'"

    # 3. no consecutive underscores
    if "__" in word_to_check:
        return False, "Cannot contain '__'"

    return True, "Valid username"

def check_word(word_to_check):
    if not re.match(r"^[A-Za-z0-9_-]+$", word_to_check):
        return False
    return True

def check_password(password):
    if not password:
        return False
    if not re.match(r"^[\x21-\x7E]+$", password):
        return False
    return True