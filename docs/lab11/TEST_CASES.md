# Academy AI Test Cases

Нақты нәтижелердің деңгейі көрсетілген: unit/widget/API PASS қолмен орындалған телефон тестін білдірмейді.

| ID | Тест атауы | Әрекеттер | Күтілетін нәтиже | Нақты нәтиже | Статус |
|---|---|---|---|---|---|
| TC01 | Қолданбаны іске қосу | Flutter тестінде қолданбаны ашу | Профиль экраны көрінеді | Widget test: экран ашылды | PASS |
| TC02 | Профильді таңдау | Есімді жазып, профильді ашу | Басты бет жүктеледі | Android іске қосу қажет | NOT RUN |
| TC03 | Бос есім | Есімсіз жалғастыру | Валидация қатесі | Widget test: Введите имя | PASS |
| TC04 | Тым ұзын есім | 41 таңба енгізу | Ұзындық шектеледі | Unit validation PASS | PASS |
| TC05 | Сабақ деректері | Каталог пен теорияны сұрау | Сабақтар оқылады | Backend regression PASS | PASS |
| TC06 | Жұмыс жасау | UUID арқылы Writing бастау | Бір жұмыс жасалады | Mobile API test PASS | PASS |
| TC07 | Қайталанған Create | Сол UUID-мен қайта жіберу | Қос жазба жоқ | Mobile API retry PASS | PASS |
| TC08 | Жұмысты өңдеу | Мәтінді save арқылы өзгерту | Жаңа мәтін мен revision | Екі API клиенті тексерілді | PASS |
| TC09 | Жұмысты жою | Дұрыс revision-мен delete | GET 404 және бос тарих | API test және restart PASS | PASS |
| TC10 | Жоюдан бас тарту | Диалогта Отмена басу | Жазба сақталады | Widget confirmation PASS | PASS |
| TC11 | Бос эссені аяқтау | Бос мәтінмен submit | 422 қатесі | Backend IELTS validation PASS | PASS |
| TC12 | Тым ұзын эссе | 20 001 таңба жіберу | 422 немесе форма қатесі | Backend және unit PASS | PASS |
| TC13 | Қате жауап нұсқасы | Бөтен option жіберу | Валидация қатесі | Backend және unit PASS | PASS |
| TC14 | Іздеу | GRAMMAR сөзін іздеу | Тиісті сабақ қалады | Unit search PASS | PASS |
| TC15 | Сүзгі | english пәнін таңдау | Python жасырылды | Unit filter PASS | PASS |
| TC16 | Сұрыптау | Ұзақтығы бойынша реттеу | 10 мин 20 минуттан бұрын | Unit sort PASS | PASS |
| TC17 | Навигация | Төменгі төрт бөлімді ашу | Тиісті экрандар көрінеді | Widget navigation PASS | PASS |
| TC18 | Кешті қайта оқу | Репозиторийді қайта құру | JSON snapshot қалпына келеді | Unit persistence PASS; толық OS restart бөлек | PASS |
| TC19 | Офлайн оқу | Тасымалдау қатесін жасау | Кеш бар, offline=true | Unit offline fallback PASS | PASS |
| TC20 | Байланысты қалпына келтіру | Сервер жауабын қалпына келтіру | Жаңа XP жүктеледі | Unit reconnect PASS | PASS |
| TC21 | Web/mobile деректері | Екі клиентпен оқу және өзгерту | Бір база, бір жаңа revision | Mobile API shared DB PASS | PASS |
| TC22 | Экран өлшемдері | 320, 390, 600 енінде ашу | Overflow жоқ | Widget tests PASS | PASS |
| TC23 | HTTP қателері | 401, 409, 422, 503 қайтару | HTTP offline деп саналмайды | Repository unit PASS | PASS |
| TC24 | Revision конфликтісі | Ескі revision-мен жою | 409, жұмыс өзгермейді | Mobile API conflict PASS | PASS |
| TC25 | Аяқталған жұмысты қорғау | Submit кейін delete | 409, нәтиже сақталады | Mobile API guard PASS | PASS |
| TC26 | Кешті сервермен бөлу | Басқа API адресімен ашу | Бөтен кеш қолданылмайды | Unit namespace PASS | PASS |
| TC27 | Бұлттық режим | mode=supabase қайтару | Жергілікті сессия тоқтайды | Unit mode guard PASS | PASS |
| TC28 | Android толық сценарий | Нақты сервермен CRUD және экрандар | Скриншоттар, CRUD және офлайн оқу | Android build/runtime дайын емес | NOT RUN |
| TC29 | Физикалық телефон | Нақты телефонда іске қосу | Құрылғыда жұмыс істейді | Физикалық құрылғы қосылмаған | NOT RUN |
| TC30 | Бұлттық PostgreSQL | Арнайы cloud test ортада іске қосу | Tenant оқшаулануы | 62 тест сыртқы орта параметрлерінсіз SKIP | NOT RUN |
