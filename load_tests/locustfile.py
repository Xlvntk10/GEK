"""ЛР 8, п. 4 — нагрузочный сценарий Locust для API «Личный словарь IELTS».

Каждый виртуальный пользователь — студент мобильного приложения: регистрируется
(уникальный тестовый email @load.test), затем просматривает, ищет, фильтрует,
добавляет, изменяет и удаляет свои слова. Запускать только против локального
изолированного сервера: python -m load_tests.run_load_tests (см. LOAD_TEST_REPORT.md).
"""
import random
import uuid

from locust import HttpUser, between, task

SKILLS = ["listening", "reading", "writing", "speaking"]
LEVELS = ["A2", "B1", "B2", "C1"]
SEARCH = ["re", "tion", "able", "ment", "zz-none"]


class StudentUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.email = f"vu-{uuid.uuid4().hex[:12]}@load.test"
        self.word_ids = []
        response = self.client.post("/api/mobile/auth/register", name="POST /auth/register",
                                    json={"email": self.email, "password": "Load2026test", "name": "Load user"})
        token = response.json().get("access_token") if response.status_code == 201 else None
        self.client.headers["Authorization"] = f"Bearer {token}" if token else ""
        for _ in range(3):
            self.create_word()

    @task(5)
    def list_words(self):
        self.client.get("/api/words", params={"limit": 50}, name="GET /words")

    @task(3)
    def search_filter_sort(self):
        self.client.get("/api/words", name="GET /words?search&filter&sort", params={
            "search": random.choice(SEARCH), "skill": random.choice(SKILLS),
            "sort_by": random.choice(["term", "difficulty", "created_at"]), "order": random.choice(["asc", "desc"])})

    @task(2)
    def create_word(self):
        term = f"word-{uuid.uuid4().hex[:10]}"
        with self.client.post("/api/words", name="POST /words", catch_response=True, json={
                "term": term, "translation": "перевод", "example": f"Example with {term}.",
                "skill": random.choice(SKILLS), "level": random.choice(LEVELS),
                "difficulty": random.randint(1, 5)}) as response:
            if response.status_code == 201:
                self.word_ids.append(response.json()["id"])
            else:
                response.failure(f"status {response.status_code}")

    @task(2)
    def read_word(self):
        if self.word_ids:
            self.client.get(f"/api/words/{random.choice(self.word_ids)}", name="GET /words/{id}")

    @task(1)
    def update_word(self):
        if self.word_ids:
            self.client.patch(f"/api/words/{random.choice(self.word_ids)}", name="PATCH /words/{id}",
                              json={"is_learned": random.random() < 0.5, "difficulty": random.randint(1, 5)})

    @task(1)
    def delete_word(self):
        if len(self.word_ids) > 3:
            word_id = self.word_ids.pop(0)
            self.client.delete(f"/api/words/{word_id}", name="DELETE /words/{id}")

    @task(1)
    def profile(self):
        self.client.get("/api/mobile/auth/me", name="GET /auth/me")
