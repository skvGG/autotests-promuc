import sys
import os
import pytest
import httpx
import json
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from helpers.auth import get_access_token


class TestShiftProcess:
    """Тесты для процесса работы со сменами"""

    def setup_class(self):
        """Настройка перед всеми тестами"""
        self.base_api_url = "https://test.promuc.local/api"
        self.session_cache = {}

        # Получаем токен для всех тестов
        auth_response = get_access_token()
        assert auth_response.status_code == 200
        self.access_token = auth_response.json()["access_token"]
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

    def test_1_user_login_and_session_creation(self):
        """Тест 1.0-1.5: Авторизация пользователя и создание сессии"""
        print("\n🔐 Тест 1: Авторизация пользователя и создание сессии")

        # 1.1 Запрос домашней страницы
        response = httpx.get(f"{self.base_api_url}/home", headers=self.headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.1 Запрос данных домашней страницы выполнен")

        # 1.2 Определение пользователя и его credentials
        user_data = response.json()
        assert "user" in user_data
        assert "roles" in user_data
        print(f"✅ 1.2 Пользователь определен: {user_data.get('user', {}).get('username', 'Unknown')}")

        # 1.3 Логирование входа пользователя в систему
        log_data = {
            "user_id": user_data["user"]["id"],
            "action": "login",
            "timestamp": datetime.now().isoformat(),
            "session_id": self.access_token[:20] + "..."
        }

        # Имитация записи в system_logs
        log_response = httpx.post(f"{self.base_api_url}/system_logs",
                                  json=log_data, headers=self.headers, verify=False)
        assert log_response.status_code in [200, 201]
        print("✅ 1.3 Запись о входе пользователя создана")

        # 1.4 Сохранение данных в кэше
        self.session_cache["user_session"] = {
            "user_id": user_data["user"]["id"],
            "access_token": self.access_token,
            "session_id": self.access_token[:20] + "...",
            "roles": user_data["roles"]
        }
        print("✅ 1.4 Данные сессии сохранены в кэше")

        # 1.5 Присвоение статуса "Begin"
        self.session_cache["user_session"]["status"] = "Begin"
        print("✅ 1.5 Статус пользователя установлен: Begin")

    def test_2_start_shift(self):
        """Тест 1.6-1.12: Начало смены"""
        print("\n🏁 Тест 2: Начало смены")

        # 1.9 Выбор режима "Начать смену"
        shift_start_data = {
            "user_id": self.session_cache["user_session"]["user_id"],
            "start_time": datetime.now().isoformat(),
            "status": "active"
        }

        # 1.10 Обновление статуса пользователя
        response = httpx.post(f"{self.base_api_url}/shift/start",
                              json=shift_start_data, headers=self.headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.10 Статус пользователя обновлен на 'active'")

        # 1.11 Присвоение статуса "Ready" в кэше
        self.session_cache["user_session"]["status"] = "Ready"
        self.session_cache["user_session"]["shift_started"] = True
        print("✅ 1.11 Статус в кэше обновлен: Ready")

        # 1.12 Публикация сообщения о начале смены
        mqtt_message = {
            "message_type": "102_AAA_0.13_Shift_Out",
            "user_id": self.session_cache["user_session"]["user_id"],
            "action": "shift_start",
            "timestamp": datetime.now().isoformat(),
            "status": "active"
        }

        # Имитация MQTT публикации
        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=mqtt_message, headers=self.headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.12 Сообщение о начале смены опубликовано")

    def test_3_manual_weight_assignment(self):
        """Тест 1.13-1.19: Ручное назначение весовых"""
        print("\n⚖️ Тест 3: Ручное назначение весовых")

        # 1.13 Назначение операторов на весовые
        assignment_data = {
            "supervisor_id": self.session_cache["user_session"]["user_id"],
            "assignments": [
                {
                    "operator_id": "operator_1",
                    "weight_locations": ["scale_1", "scale_2"],
                    "assigned_at": datetime.now().isoformat()
                }
            ]
        }

        # 1.15 Изменение привязки пользователя к локации
        response = httpx.post(f"{self.base_api_url}/user_to_location",
                              json=assignment_data, headers=self.headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.15 Привязка пользователя к локациям обновлена")

        # 1.16 Логирование действий пользователя
        log_data = {
            "user_id": self.session_cache["user_session"]["user_id"],
            "action": "weight_assignment",
            "target_users": ["operator_1"],
            "locations": ["scale_1", "scale_2"],
            "timestamp": datetime.now().isoformat()
        }

        log_response = httpx.post(f"{self.base_api_url}/users_locations",
                                  json=log_data, headers=self.headers, verify=False)
        assert log_response.status_code in [200, 201]
        print("✅ 1.16 Действие пользователя записано в users_locations")

        # 1.17 Публикация сообщения о назначении
        mqtt_message = {
            "message_type": "101_AAA_0.12_UserToLocation_Out",
            "supervisor_id": self.session_cache["user_session"]["user_id"],
            "assignments": assignment_data["assignments"],
            "timestamp": datetime.now().isoformat()
        }

        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=mqtt_message, headers=self.headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.17 Сообщение о назначении оператора опубликовано")

    def test_4_pause_shift(self):
        """Тест 1.20-1.22: Пауза в смене"""
        print("\n⏸️ Тест 4: Пауза в смене")

        # 1.20 Выбор режима "Перерыв"
        pause_data = {
            "user_id": self.session_cache["user_session"]["user_id"],
            "action": "pause",
            "pause_time": datetime.now().isoformat()
        }

        # 1.20 Обновление статуса пользователя
        response = httpx.post(f"{self.base_api_url}/shift/pause",
                              json=pause_data, headers=self.headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.20 Статус пользователя обновлен на 'pause'")

        # 1.21 Присвоение статуса "pause" в кэше
        self.session_cache["user_session"]["status"] = "pause"
        print("✅ 1.21 Статус в кэше обновлен: pause")

        # 1.22 Публикация сообщения о паузе
        mqtt_message = {
            "message_type": "102_AAA_0.13_Shift_Out",
            "user_id": self.session_cache["user_session"]["user_id"],
            "action": "shift_pause",
            "timestamp": datetime.now().isoformat(),
            "status": "pause"
        }

        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=mqtt_message, headers=self.headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.22 Сообщение о паузе смены опубликовано")

    def test_5_end_shift(self):
        """Тест 1.23-1.26: Завершение смены"""
        print("\n🛑 Тест 5: Завершение смены")

        # 1.24 Завершение смены
        end_shift_data = {
            "user_id": self.session_cache["user_session"]["user_id"],
            "end_time": datetime.now().isoformat(),
            "status": "ended"
        }

        response = httpx.post(f"{self.base_api_url}/shift/end",
                              json=end_shift_data, headers=self.headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.24 Смена завершена, статус пользователя обновлен")

        # 1.25 Удаление session_id из кэша
        if "user_session" in self.session_cache:
            del self.session_cache["user_session"]
        print("✅ 1.25 Сессия удалена из кэша")

        # 1.26 Публикация сообщения о выходе из системы
        mqtt_message = {
            "message_type": "100_AAA_0.11_LogInOut_Out",
            "user_id": self.session_cache.get("user_session", {}).get("user_id", "unknown"),
            "action": "logout",
            "timestamp": datetime.now().isoformat(),
            "status": "ended"
        }

        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=mqtt_message, headers=self.headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.26 Сообщение о выходе из системы опубликовано")

    def test_6_operator_workflow(self):
        """Тест для рабочего процесса оператора"""
        print("\n👨‍💼 Тест 6: Рабочий процесс оператора")

        # Авторизация оператора
        auth_response = get_access_token()
        assert auth_response.status_code == 200
        operator_token = auth_response.json()["access_token"]
        operator_headers = {
            "Authorization": f"Bearer {operator_token}",
            "Content-Type": "application/json"
        }

        # 1.6 Нажатие "начать смену" оператором
        operator_shift_data = {
            "user_id": "operator_1",
            "start_time": datetime.now().isoformat(),
            "status": "Active"
        }

        response = httpx.post(f"{self.base_api_url}/shift/start",
                              json=operator_shift_data, headers=operator_headers, verify=False)
        assert response.status_code == 200
        print("✅ 1.6 Оператор начал смену")

        # 1.8 Присвоение статуса "Active" в кэше
        operator_session = {
            "user_id": "operator_1",
            "status": "Active",
            "shift_started": True
        }
        print("✅ 1.8 Статус оператора в кэше: Active")

        # 1.9 Публикация сообщения о работе оператора в смене
        mqtt_message = {
            "message_type": "102_AAA_0.13_Shift_Out",
            "user_id": "operator_1",
            "action": "operator_shift_start",
            "timestamp": datetime.now().isoformat(),
            "status": "Active"
        }

        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=mqtt_message, headers=operator_headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.9 Сообщение о работе оператора опубликовано")

        # 1.10 Запрос данных о назначенных весовых
        locations_response = httpx.get(f"{self.base_api_url}/users_locations/operator_1",
                                       headers=operator_headers, verify=False)
        assert locations_response.status_code == 200
        assigned_locations = locations_response.json()
        print(f"✅ 1.10 Получены назначенные весовые: {assigned_locations}")

        # 1.12 Публикация сообщения о назначении оператора
        assignment_mqtt_message = {
            "message_type": "101_AAA_0.12_UserToLocation_Out",
            "operator_id": "operator_1",
            "locations": assigned_locations.get("locations", []),
            "timestamp": datetime.now().isoformat(),
            "action": "assignment_info"
        }

        mqtt_response = httpx.post(f"{self.base_api_url}/mqtt/publish",
                                   json=assignment_mqtt_message, headers=operator_headers, verify=False)
        assert mqtt_response.status_code in [200, 202]
        print("✅ 1.12 Сообщение о назначении оператора опубликовано")


def test_complete_shift_scenario():
    """Полный сценарий работы со сменами"""
    test_class = TestShiftProcess()
    test_class.setup_class()

    # Выполняем все тесты по порядку
    test_class.test_1_user_login_and_session_creation()
    test_class.test_2_start_shift()
    test_class.test_3_manual_weight_assignment()
    test_class.test_4_pause_shift()
    test_class.test_5_end_shift()
    test_class.test_6_operator_workflow()

    print("\n🎉 Все тесты процесса работы со сменами завершены успешно!")


if __name__ == "__main__":
    test_complete_shift_scenario()