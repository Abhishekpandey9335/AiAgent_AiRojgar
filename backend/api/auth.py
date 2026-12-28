"""Sign up, log in and log out. Passwords are hashed by Django."""
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle


class LoginThrottle(AnonRateThrottle):
    scope = "login"
    rate = "8/min"


class SignupThrottle(AnonRateThrottle):
    scope = "signup"
    rate = "10/hour"


def _credentials(request):
    data = request.data if isinstance(request.data, dict) else {}
    return str(data.get("username", "")).strip().lower(), str(data.get("password", ""))


def _signed_in(user):
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "username": user.username})


def _error(message):
    return Response({"error": message}, status=400)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([SignupThrottle])
def signup(request):
    username, password = _credentials(request)
    if not (3 <= len(username) <= 60) or not username.replace(chr(64), str()).replace(chr(45), str()).replace("_", "").replace(".", "").isalnum():
        return _error("Enter a username or email, 3 to 60 characters.")
    try:
        validate_password(password, User(username=username))
        return _signed_in(User.objects.create_user(username, password=password))
    except ValidationError as error:
        return _error(" ".join(error.messages))
    except IntegrityError:
        return _error("This username is already taken.")


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login(request):
    username, password = _credentials(request)
    user = authenticate(username=username, password=password)
    return _signed_in(user) if user else _error("Wrong username or password.")


@api_view(["GET"])
def me(request):
    return Response({"username": request.user.username})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)
