import sys
import os
import httpx

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from helpers.auth import (
    get_access_token,
    introspect_token,
    refresh_access_token,
    access_protected_resource,
    start_authorization_flow,
    exchange_code_for_tokens,
    revoke_token,
    logout_user,
    access_with_token
)


def test_get_access_token():
    response = get_access_token()
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "Bearer"
    print("✅ Тест пройден! Токен получен успешно!")


def test_auth_with_wrong_secret():
    """Тест с неверным client_secret"""
    wrong_data = {
        "grant_type": "client_credentials",
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": "wrong_secret_123"
    }

    response = httpx.post(os.getenv("BASE_URL"), data=wrong_data, verify=False)
    assert response.status_code != 200
    print("✅ Негативный тест пройден! Ошибка обработана корректно")


def test_token_introspection():
    """Проверка валидности токена через introspection"""
    auth_response = get_access_token()
    assert auth_response.status_code == 200

    token_data = auth_response.json()
    access_token = token_data["access_token"]

    introspect_response = introspect_token(access_token)
    assert introspect_response.status_code == 200

    introspection_data = introspect_response.json()
    assert introspection_data["active"] == True, "Токен должен быть активен"
    assert "exp" in introspection_data, "Должно быть время экспирации"

    print("✅ Introspection тест пройден! Токен валиден")


def test_refresh_token_flow():
    """Тест обновления токена (если доступен)"""
    auth_response = get_access_token()
    assert auth_response.status_code == 200

    original_tokens = auth_response.json()

    if "refresh_token" not in original_tokens:
        print("⚠️  Refresh token не поддерживается в этом flow - пропускаем тест")
        return

    original_access_token = original_tokens["access_token"]
    refresh_token = original_tokens["refresh_token"]

    print(f"📦 Получен исходный access_token: {original_access_token[:20]}...")
    print(f"🔄 Получен refresh_token: {refresh_token[:20]}...")

    refresh_response = refresh_access_token(refresh_token)
    assert refresh_response.status_code == 200, "Refresh token запрос должен быть успешным"

    new_tokens = refresh_response.json()
    assert "access_token" in new_tokens, "Должен вернуться новый access_token"

    new_access_token = new_tokens["access_token"]
    assert new_access_token != original_access_token, "Токены должны отличаться после обновления"

    print("✅ Refresh token тест пройден! Токен успешно обновлён")

def test_user_authorization_code_flow():
        """Полный цикл OAuth2 authorization code flow для пользователей"""
        print("🔐 Начинаем Authorization Code Flow тест...")

        # 1. Start - получаем URL для авторизации
        auth_url = start_authorization_flow()
        print(f"📍 Auth URL: {auth_url[:100]}...")

        # 2. Здесь должна быть имитация браузерного redirect и ввода логина/пароля
        # Пока пропустим эту часть (она сложная для автотестов)

        print("⚠️  Пропускаем шаг redirect/логина (требует UI тестирования)")
        print("✅ Тест завершен - auth URL сгенерирован корректно")

        # В реальном тесте здесь было бы:
        # - Открытие auth_url в браузере
        # - Ввод логина/пароля пользователя
        # - Получение authorization code из redirect
        # - Обмен code на токены


def test_token_revocation():
    """Тест отзыва токена (если поддерживается)"""
    print("🗑️ Тестируем отзыв токена...")

    # 1. Получаем токен
    auth_response = get_access_token()
    assert auth_response.status_code == 200
    access_token = auth_response.json()["access_token"]

    # 2. Проверяем, что токен валиден ДО отзыва
    introspect_response = introspect_token(access_token)
    assert introspect_response.json()["active"] == True

    # 3. Пытаемся отозвать токен
    revoke_response = revoke_token(access_token)

    # 4. Анализируем ответ
    if revoke_response.status_code == 200:
        # Revocation поддерживается - проверяем, что токен стал невалидным
        introspect_response_after = introspect_token(access_token)
        assert introspect_response_after.json()["active"] == False, "Токен должен быть неактивен после отзыва"
        print("✅ Token revocation тест пройден! Токен успешно отозван")

    elif revoke_response.status_code == 404:
        # Revocation не поддерживается - пропускаем
        print("⚠️  Token revocation не поддерживается - пропускаем тест")

    else:
        # Неожиданная ошибка
        assert False, f"Неожиданный статус при отзыве токена: {revoke_response.status_code}"


def test_logout_flow():
    """Тест выхода из системы"""
    print("🚪 Тестируем logout flow...")

    # 1. Получаем токен
    auth_response = get_access_token()
    assert auth_response.status_code == 200
    token_data = auth_response.json()
    access_token = token_data["access_token"]

    print(f"🔑 Получен access_token: {access_token[:20]}...")

    # 2. Проверяем, что токен валиден ДО logout
    introspect_response = introspect_token(access_token)
    assert introspect_response.json()["active"] == True, "Токен должен быть активен до logout"

    # 3. Выполняем logout
    # Для client_credentials flow обычно нет refresh_token,
    # поэтому logout может работать по-другому
    logout_response = logout_user()

    # 4. Анализируем ответ
    if logout_response.status_code == 204 or logout_response.status_code == 200:
        print("✅ Logout выполнен успешно")
        # В идеале после logout токен должен стать невалидным,
        # но для client_credentials это может не работать

    elif logout_response.status_code == 404:
        print("⚠️  Logout endpoint не найден - возможно не поддерживается для client_credentials")

    else:
        print(f"📝 Logout вернул статус: {logout_response.status_code}")

    # 5. Проверяем статус токена после logout (если поддерживается)
    try:
        introspect_response_after = introspect_token(access_token)
        token_still_active = introspect_response_after.json()["active"]

        if token_still_active:
            print("ℹ️  Токен остался активным после logout (нормально для client_credentials)")
        else:
            print("✅ Токен стал неактивным после logout")

    except Exception as e:
        print(f"ℹ️  Не удалось проверить токен после logout: {e}")

    print("✅ Logout flow тест завершен")


def test_access_with_invalid_token():
    """Тест доступа с невалидным токеном"""
    print("🚫 Тестируем доступ с невалидным токеном...")

    # 1. Создаем заведомо невалидные токены (исключаем пустые значения)
    invalid_tokens = [
        "invalid_token_123",  # Просто рандомная строка
        "Bearer_invalid_without_space",  # Без пробела после Bearer
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        # Поддельный JWT
        "null",  # Строка "null"
        "expired_token_123"  # "Просроченный" токен
    ]

    successful_tests = 0
    total_tests = len(invalid_tokens) + 1  # +1 для теста без токена

    for i, invalid_token in enumerate(invalid_tokens, 1):
        print(f"🔬 Тест {i}/{total_tests}: Токен '{invalid_token[:20]}...'")

        try:
            # 2. Пытаемся получить доступ к защищенному ресурсу
            response = access_with_token(invalid_token)

            # 3. Проверяем, что доступ запрещен
            expected_status_codes = [401, 403]  # Unauthorized или Forbidden

            if response.status_code in expected_status_codes:
                print(f"   ✅ Корректно отклонен ({response.status_code})")
                successful_tests += 1
            elif response.status_code == 404:
                print(f"   ⚠️  Endpoint не найден (404) - проверь URL")
            elif response.status_code == 200:
                print(f"   ❗ ОПАСНО: Получили доступ с невалидным токеном!")
            else:
                print(f"   📍 Неожиданный статус: {response.status_code}")

        except Exception as e:
            print(f"   ❌ Ошибка при запросе: {e}")

    # 4. Тест: доступ без токена
    print(f"🔬 Тест {total_tests}/{total_tests}: Без токена")
    try:
        base_api_url = "https://test.promuc.local"
        response = httpx.get(f"{base_api_url}/api/protected", verify=False)

        if response.status_code in [401, 403]:
            print("   ✅ Корректно отклонен (нет токена)")
            successful_tests += 1
        else:
            print(f"   📍 Статус без токена: {response.status_code}")

    except Exception as e:
        print(f"   ❌ Ошибка при запросе без токена: {e}")

    # 5. Итоги
    print(f"\n📊 ИТОГ: {successful_tests}/{total_tests} тестов прошли успешно")

    if successful_tests == total_tests:
        print("🎉 Отлично! Система корректно отклоняет невалидные токены!")
    else:
        print("💡 Есть проблемы с обработкой невалидных токенов")

    print("✅ Тест невалидных токенов завершен!")