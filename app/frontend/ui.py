"""ЛР 5–6: веб-интерфейс Academy AI на Streamlit.

Интерфейс ничего не знает о базе данных: все данные приходят по HTTP (JSON)
из FastAPI-бэкенда. Адрес бэкенда берётся из переменной окружения BACKEND_URL,
поэтому в Docker Compose он равен http://backend:8000, а локально — 127.0.0.1:8000.

Запуск:  streamlit run app/frontend/ui.py
"""
import os

import requests
import streamlit as st

BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 10
SKILLS = {"listening": "Listening", "reading": "Reading", "writing": "Writing", "speaking": "Speaking"}
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
SORTS = {"created_at": "Дата добавления", "term": "Слово", "difficulty": "Сложность", "level": "Уровень"}


class ApiError(Exception):
    pass


def api(method: str, path: str, **kwargs):
    """Единая точка HTTP-запросов: понятные сообщения вместо трассировки."""
    try:
        response = requests.request(method, f"{BASE_URL}{path}", timeout=TIMEOUT, **kwargs)
    except requests.ConnectionError as exc:
        raise ApiError(f"Бэкенд недоступен по адресу {BASE_URL}. Запустите FastAPI (uvicorn app.main:app).") from exc
    except requests.Timeout as exc:
        raise ApiError("Бэкенд не ответил за 10 секунд. Повторите попытку.") from exc
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = response.text
        if isinstance(detail, list):  # ошибки валидации 422 от Pydantic
            detail = "; ".join(f"{'.'.join(map(str, e.get('loc', [])[1:]))}: {e.get('msg')}" for e in detail)
        raise ApiError(f"Ошибка {response.status_code}: {detail}")
    return response


def fetch_words(params: dict) -> tuple[list[dict], int]:
    response = api("GET", "/api/words", params={k: v for k, v in params.items() if v not in (None, "", "all")})
    return response.json(), int(response.headers.get("x-total-count", 0))


def fetch_lessons() -> list[dict]:
    return api("GET", "/api/lessons").json()


st.set_page_config(page_title="Academy AI — IELTS", page_icon="📘", layout="wide")
st.title("📘 Academy AI — подготовка к IELTS")
st.write("Личный словарь IELTS: поиск, фильтры и добавление слов через REST API на FastAPI.")

with st.sidebar:
    st.header("О проекте")
    st.markdown(
        "**Academy AI** — информационная система подготовки к IELTS: уроки, тренировки "
        "Listening/Reading/Writing/Speaking, планировщик и словарь.\n\n"
        "**Архитектура:** Streamlit → HTTP/JSON → FastAPI → SQLModel → SQLite."
    )
    st.caption(f"Бэкенд: `{BASE_URL}`")
    try:
        health = api("GET", "/api/health").json()
        st.success(f"API доступно · схема {health.get('schema')}")
    except ApiError as error:
        st.error(str(error))
    st.markdown(f"[Swagger UI]({BASE_URL}/docs)")

tab_words, tab_add, tab_lessons = st.tabs(["📋 Личный словарь", "➕ Добавить слово", "📚 Уроки"])

with tab_words:
    col_search, col_skill, col_level = st.columns([3, 2, 1])
    search = col_search.text_input("Поиск по слову, переводу или примеру", placeholder="например, resilient")
    skill = col_skill.selectbox("Навык", ["all", *SKILLS], format_func=lambda s: "Все" if s == "all" else SKILLS[s])
    level = col_level.selectbox("Уровень", ["all", *LEVELS], format_func=lambda s: "Все" if s == "all" else s)
    col_range, col_learned, col_sort, col_order = st.columns([2, 1, 1, 1])
    difficulty = col_range.slider("Сложность (от и до)", 1, 5, (1, 5))
    learned = col_learned.selectbox("Статус", ["all", "true", "false"],
                                    format_func={"all": "Все", "true": "Выучено", "false": "Учу"}.get)
    sort_by = col_sort.selectbox("Сортировка", list(SORTS), format_func=SORTS.get)
    order = col_order.radio("Порядок", ["desc", "asc"], horizontal=True,
                            format_func={"desc": "↓", "asc": "↑"}.get)
    params = {"search": search.strip(), "skill": skill, "level": level, "is_learned": learned,
              "min_difficulty": difficulty[0], "max_difficulty": difficulty[1],
              "sort_by": sort_by, "order": order, "limit": 200}
    try:
        words, total = fetch_words(params)
    except ApiError as error:
        st.error(str(error))
        words, total = [], 0
    st.caption(f"Найдено: {total}")
    if words:
        st.dataframe(
            [{"ID": w["id"], "Слово": w["term"], "Перевод": w["translation"], "Пример": w["example"],
              "Навык": SKILLS.get(w["skill"], w["skill"]), "Уровень": w["level"],
              "Сложность": "★" * w["difficulty"], "Выучено": w["is_learned"]} for w in words],
            hide_index=True, width="stretch",
        )
    else:
        st.info("Слов не найдено. Измените фильтры или добавьте слово на вкладке «Добавить слово».")

    if words:
        st.subheader("Изменить или удалить")
        choice = st.selectbox("Слово", words, format_func=lambda w: f"#{w['id']} {w['term']} — {w['translation']}")
        col_edit, col_delete = st.columns(2)
        with col_edit.form("edit_form"):
            new_translation = st.text_input("Перевод", value=choice["translation"])
            new_difficulty = st.slider("Сложность", 1, 5, choice["difficulty"])
            new_learned = st.checkbox("Выучено", value=choice["is_learned"])
            if st.form_submit_button("💾 Сохранить изменения (PATCH)"):
                changes = {k: v for k, v in {"translation": new_translation.strip(), "difficulty": new_difficulty,
                           "is_learned": new_learned}.items() if v != choice[k]}
                if not changes:
                    st.info("Изменений нет.")
                else:
                    try:
                        api("PATCH", f"/api/words/{choice['id']}", json=changes)
                        st.success("Слово обновлено")
                        st.rerun()
                    except ApiError as error:
                        st.error(str(error))
        with col_delete:
            st.warning(f"Удаление «{choice['term']}» нельзя отменить.")
            confirm = st.checkbox("Да, я хочу удалить это слово", key=f"confirm-{choice['id']}")
            if st.button("🗑 Удалить (DELETE)", disabled=not confirm, type="primary"):
                try:
                    api("DELETE", f"/api/words/{choice['id']}")
                    st.success("Слово удалено")
                    st.rerun()
                except ApiError as error:
                    st.error(str(error))

with tab_add:
    with st.form("add_form", clear_on_submit=True):
        st.subheader("Новое слово")
        term = st.text_input("Слово или фраза на английском *", max_chars=80)
        translation = st.text_input("Перевод *", max_chars=120)
        example = st.text_area("Пример использования", max_chars=300)
        c1, c2, c3 = st.columns(3)
        new_skill = c1.selectbox("Навык IELTS", list(SKILLS), format_func=SKILLS.get)
        new_level = c2.selectbox("Уровень CEFR", LEVELS, index=2)
        new_diff = c3.slider("Сложность", 1, 5, 3)
        if st.form_submit_button("Сохранить", type="primary"):
            if not term.strip() or not translation.strip():
                st.error("Заполните обязательные поля: слово и перевод.")
            else:
                try:
                    created = api("POST", "/api/words", json={
                        "term": term, "translation": translation, "example": example,
                        "skill": new_skill, "level": new_level, "difficulty": new_diff}).json()
                    st.success(f"Слово «{created['term']}» сохранено (id={created['id']}). Оно уже в таблице.")
                except ApiError as error:
                    st.error(str(error))

with tab_lessons:
    st.caption("Только чтение: каталог уроков из основной базы (GET /api/lessons).")
    try:
        lessons = fetch_lessons()
        subjects = sorted({lesson["subject"] for lesson in lessons})
        subject = st.selectbox("Предмет", ["all", *subjects], format_func=lambda s: "Все" if s == "all" else s)
        st.dataframe(
            [{"Урок": lesson["title"], "Предмет": lesson["subject"], "Уровень": lesson["level"],
              "Минут": lesson["duration_minutes"], "Заданий": lesson["exercise_count"]}
             for lesson in lessons if subject in ("all", lesson["subject"])],
            hide_index=True, width="stretch",
        )
    except (ApiError, KeyError) as error:
        st.error(f"Не удалось загрузить уроки: {error}")
