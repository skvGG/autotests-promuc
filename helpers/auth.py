import httpx
import os
from dotenv import load_dotenv

load_dotenv()


def get_access_token():
    data = {
        "grant_type": "client_credentials",
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET")
    }

    response = httpx.post(os.getenv("BASE_URL"), data=data, verify=False)
    return response


def introspect_token(access_token: str):
    """
    Проверяет валидность токена через Keycloak introspection
    """
    introspection_url = os.getenv("BASE_URL").replace("/token", "/token/introspect")

    data = {
        "token": access_token,
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET")
    }

    response = httpx.post(introspection_url, data=data, verify=False)
    return response


def refresh_access_token(refresh_token: str):
    """
    Обновляет access_token с помощью refresh_token
    """
    refresh_url = os.getenv("BASE_URL")  # тот же endpoint /token

    data = {
        "grant_type": "refresh_token",
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET"),
        "refresh_token": refresh_token
    }

    response = httpx.post(refresh_url, data=data, verify=False)
    return response


def access_protected_resource(access_token: str, endpoint: str = "/api/protected"):
    """
    Доступ к защищенному endpoint с токеном
    """
    # Базовый URL твоего приложения (замени на реальный)
    base_api_url = "https://17.keycloak.promuc.local"  # пример, замени на реальный

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.get(f"{base_api_url}{endpoint}", headers=headers, verify=False)
    return response


def start_authorization_flow():
    """
    Начинает OAuth2 authorization code flow
    Возвращает URL для redirect на Keycloak
    """
    auth_url = "https://17.keycloak.promuc.local/auth/realms/weigh-keycloak-dev/protocol/openid-connect/auth"

    params = {
        "client_id": "ui_prom_uc_client",  # client_id для UI
        "response_type": "code",
        "redirect_uri": "https://test.promuc.local/callback",  # URI callback твоего приложения
        "scope": "openid profile email",
        "state": "random_state_123"  # защита от CSRF
    }

    # Возвращаем URL для redirect
    return f"{auth_url}?{httpx.QueryParams(params)}"


def exchange_code_for_tokens(authorization_code: str):
    """
    Обменивает authorization code на токены
    """
    token_url = os.getenv("BASE_URL")

    data = {
        "grant_type": "authorization_code",
        "client_id": "ui_prom_uc_client",
        "client_secret": "secret_ui_client",  # нужен секрет для UI client
        "code": authorization_code,
        "redirect_uri": "https://test.promuc.local/callback"
    }

    response = httpx.post(token_url, data=data, verify=False)
    return response


def revoke_token(token: str, token_type_hint: str = "access_token"):
    """
    Отзывает токен (делает его невалидным)
    """
    revocation_url = os.getenv("BASE_URL").replace("/token", "/token/revoke")

    data = {
        "token": token,
        "token_type_hint": token_type_hint,
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET")
    }

    response = httpx.post(revocation_url, data=data, verify=False)
    return response


def logout_user(refresh_token: str = None):
    """
    Выход из системы (logout)
    """
    logout_url = os.getenv("BASE_URL").replace("/token", "/logout")

    data = {
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET")
    }

    # Если передан refresh_token, добавляем его для полного logout
    if refresh_token:
        data["refresh_token"] = refresh_token

    response = httpx.post(logout_url, data=data, verify=False)
    return response


def access_with_token(access_token: str, endpoint: str = "/api/protected"):
    """
    Доступ к защищенному endpoint с произвольным токеном
    """
    # Базовый URL твоего приложения (замени на реальный)
    base_api_url = "https://test.promuc.local"  # пример, замени на реальный

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.get(f"{base_api_url}{endpoint}", headers=headers, verify=False)
    return response


def get_user_info(access_token: str):
    """
    Получение информации о пользователе
    """
    userinfo_url = os.getenv("BASE_URL").replace("/token", "/userinfo")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.get(userinfo_url, headers=headers, verify=False)
    return response


def start_shift(access_token: str, user_data: dict):
    """
    Начало смены пользователя
    """
    base_api_url = "https://test.promuc.local/api"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.post(f"{base_api_url}/shift/start",
                          json=user_data, headers=headers, verify=False)
    return response


def pause_shift(access_token: str, pause_data: dict):
    """
    Пауза смены
    """
    base_api_url = "https://test.promuc.local/api"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.post(f"{base_api_url}/shift/pause",
                          json=pause_data, headers=headers, verify=False)
    return response


def end_shift(access_token: str, end_data: dict):
    """
    Завершение смены
    """
    base_api_url = "https://test.promuc.local/api"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.post(f"{base_api_url}/shift/end",
                          json=end_data, headers=headers, verify=False)
    return response


def assign_user_to_location(access_token: str, assignment_data: dict):
    """
    Назначение пользователя на локацию
    """
    base_api_url = "https://test.promuc.local/api"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    response = httpx.post(f"{base_api_url}/user_to_location",
                          json=assignment_data, headers=headers, verify=False)
    return response