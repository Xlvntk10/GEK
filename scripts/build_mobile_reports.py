"""Build the three Kazakh lab reports using the bundled document Python runtime."""
from pathlib import Path
import csv
import json
import textwrap
from xml.etree import ElementTree as ET
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
EVIDENCE = DOCS / 'lab11/evidence'
SCREENSHOTS = DOCS / 'lab11/screenshots'
FONT = 'C:/Windows/Fonts/arial.ttf'


def diagram():
    image = Image.new('RGB', (1500, 900), '#ffffff')
    d = ImageDraw.Draw(image)
    f = ImageFont.truetype(FONT, 28)
    bold = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 31)
    def box(x, y, w, h, title, lines, color):
        d.rounded_rectangle((x,y,x+w,y+h), radius=20, fill=color, outline='#456c43', width=2)
        d.text((x+22,y+18), title, font=bold, fill='#252c29')
        for i,line in enumerate(lines):
            d.text((x+22,y+65+i*36), line, font=f, fill='#252c29')
    def arrow(x1,y1,x2,y2):
        d.line((x1,y1,x2,y2), fill='#456c43', width=5)
        if y1 == y2:
            d.polygon([(x2,y2),(x2-16,y2-10),(x2-16,y2+10)],fill='#456c43')
        else:
            d.polygon([(x2,y2),(x2-10,y2-16),(x2+10,y2-16)],fill='#456c43')
    box(60,40,860,180,'Presentation Layer',['Flutter экрандары және навигация','Басты бет · кітапхана · IELTS · профиль'],'#eaf0e3')
    box(60,270,860,160,'Business Logic Layer',['StudyController · Validation · filterLessons'],'#efedf9')
    box(60,480,860,160,'Data Layer',['AcademyRepository · HTTP JSON','SharedPreferences тұрақты кеші'],'#fff5d8')
    box(60,700,860,150,'Бұрыннан бар FastAPI',['REST API → SQLModel → SQLite'],'#eaf0e3')
    box(1000,700,440,150,'React веб-клиенті',['Сол сервер және база'],'#f7f8fa')
    for y in [220,430,640]: arrow(480,y,480,y+50 if y!=640 else 700)
    arrow(920,775,1000,775)
    image.save(DOCS/'lab9/architecture.png')


def wireframes():
    labels = [
        ('Профильді таңдау',['Academy AI','Есімді енгізу','Профильді ашу','Жергілікті режим']),
        ('Басты бет',['Сәлемдесу','Оқуды жалғастыру','XP / серия / сабақ','IELTS Studio']),
        ('Кітапхана',['Іздеу өрісі','Пән сүзгісі','Сұрыптау','Сабақ карточкалары']),
        ('Сабақ теориясы',['Атауы және сипаттама','Теория блоктары','Мысал және код','Артқа оралу']),
        ('IELTS Studio',['Дағдыны таңдау','Жаңа жұмыс','Іздеу / күй сүзгісі','Жұмыстар тізімі']),
        ('Редактор',['Тапсырма мәтіні','Жауап өрісі','Сақтау / аяқтау','Жоюды растау']),
        ('Профиль',['Есім және деңгей','Жетістіктер','Деректерді жаңарту','Есімді ауыстыру']),
    ]
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1540" height="570" viewBox="0 0 1540 570"><rect width="1540" height="570" fill="white"/>']
    for i,(title,items) in enumerate(labels):
        x=10+i*220
        parts.append(f'<rect x="{x}" y="20" width="210" height="520" rx="24" fill="#f7f8fa" stroke="#456c43" stroke-width="2"/><text x="{x+12}" y="60" font-family="Arial" font-size="16" fill="#252c29">{title}</text>')
        for j,label in enumerate(items):
            y=90+j*90
            parts.append(f'<rect x="{x+12}" y="{y}" width="186" height="72" rx="10" fill="{ "#eaf0e3" if j==0 else "white"}" stroke="#d8dfd5"/><text x="{x+20}" y="{y+40}" font-family="Arial" font-size="13">{label}</text>')
        parts.append(f'<text x="{x+12}" y="505" font-family="Arial" font-size="11">Басты · Сабақ · IELTS · Профиль</text>')
    parts.append('</svg>')
    (DOCS/'lab9/wireframes.svg').write_text(''.join(parts), encoding='utf8')


def testcases(integration):
    rows = [
        ('Қолданбаны іске қосу','Flutter тестінде қолданбаны ашу','Профиль экраны көрінеді','Widget test: экран ашылды','PASS'),
        ('Профильді таңдау','Есімді жазып, профильді ашу','Басты бет жүктеледі','Android integration' if integration else 'Android іске қосу қажет','PASS' if integration else 'NOT RUN'),
        ('Бос есім','Есімсіз жалғастыру','Валидация қатесі','Widget test: Введите имя','PASS'),
        ('Тым ұзын есім','41 таңба енгізу','Ұзындық шектеледі','Unit validation PASS','PASS'),
        ('Сабақ деректері','Каталог пен теорияны сұрау','Сабақтар оқылады','Backend regression PASS','PASS'),
        ('Жұмыс жасау','UUID арқылы Writing бастау','Бір жұмыс жасалады','Mobile API test PASS','PASS'),
        ('Қайталанған Create','Сол UUID-мен қайта жіберу','Қос жазба жоқ','Mobile API retry PASS','PASS'),
        ('Жұмысты өңдеу','Мәтінді save арқылы өзгерту','Жаңа мәтін мен revision','Екі API клиенті тексерілді','PASS'),
        ('Жұмысты жою','Дұрыс revision-мен delete','GET 404 және бос тарих','API test және restart PASS','PASS'),
        ('Жоюдан бас тарту','Диалогта Отмена басу','Жазба сақталады','Widget confirmation PASS','PASS'),
        ('Бос эссені аяқтау','Бос мәтінмен submit','422 қатесі','Backend IELTS validation PASS','PASS'),
        ('Тым ұзын эссе','20 001 таңба жіберу','422 немесе форма қатесі','Backend және unit PASS','PASS'),
        ('Қате жауап нұсқасы','Бөтен option жіберу','Валидация қатесі','Backend және unit PASS','PASS'),
        ('Іздеу','GRAMMAR сөзін іздеу','Тиісті сабақ қалады','Unit search PASS','PASS'),
        ('Сүзгі','english пәнін таңдау','Python жасырылды','Unit filter PASS','PASS'),
        ('Сұрыптау','Ұзақтығы бойынша реттеу','10 мин 20 минуттан бұрын','Unit sort PASS','PASS'),
        ('Навигация','Төменгі төрт бөлімді ашу','Тиісті экрандар көрінеді','Widget navigation PASS','PASS'),
        ('Кешті қайта оқу','Репозиторийді қайта құру','JSON snapshot қалпына келеді','Unit persistence PASS; толық OS restart бөлек','PASS'),
        ('Офлайн оқу','Тасымалдау қатесін жасау','Кеш бар, offline=true','Unit offline fallback PASS','PASS'),
        ('Байланысты қалпына келтіру','Сервер жауабын қалпына келтіру','Жаңа XP жүктеледі','Unit reconnect PASS','PASS'),
        ('Web/mobile деректері','Екі клиентпен оқу және өзгерту','Бір база, бір жаңа revision','Mobile API shared DB PASS','PASS'),
        ('Экран өлшемдері','320, 390, 600 енінде ашу','Overflow жоқ','Widget tests PASS','PASS'),
        ('HTTP қателері','401, 409, 422, 503 қайтару','HTTP offline деп саналмайды','Repository unit PASS','PASS'),
        ('Revision конфликтісі','Ескі revision-мен жою','409, жұмыс өзгермейді','Mobile API conflict PASS','PASS'),
        ('Аяқталған жұмысты қорғау','Submit кейін delete','409, нәтиже сақталады','Mobile API guard PASS','PASS'),
        ('Кешті сервермен бөлу','Басқа API адресімен ашу','Бөтен кеш қолданылмайды','Unit namespace PASS','PASS'),
        ('Бұлттық режим','mode=supabase қайтару','Жергілікті сессия тоқтайды','Unit mode guard PASS','PASS'),
        ('Android толық сценарий','Нақты сервермен CRUD және экрандар','Скриншоттар, CRUD және офлайн оқу','Android integration' if integration else 'Android build/runtime дайын емес','PASS' if integration else 'NOT RUN'),
        ('Физикалық телефон','Нақты телефонда іске қосу','Құрылғыда жұмыс істейді','Физикалық құрылғы қосылмаған','NOT RUN'),
        ('Бұлттық PostgreSQL','Арнайы cloud test ортада іске қосу','Tenant оқшаулануы','62 тест сыртқы орта параметрлерінсіз SKIP','NOT RUN'),
    ]
    result=[(f'TC{i:02}',*r) for i,r in enumerate(rows,1)]
    headers=['ID','Тест атауы','Әрекеттер','Күтілетін нәтиже','Нақты нәтиже','Статус']
    with (DOCS/'lab11/TEST_CASES.csv').open('w',newline='',encoding='utf-8-sig') as out:
        writer=csv.writer(out);writer.writerow(headers);writer.writerows(result)
    md='# Academy AI Test Cases\n\nНақты нәтижелердің деңгейі көрсетілген: unit/widget/API PASS қолмен орындалған телефон тестін білдірмейді.\n\n'
    md+='| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*6)+'|\n'
    md+='\n'.join('| '+' | '.join(row)+' |' for row in result)+'\n'
    (DOCS/'lab11/TEST_CASES.md').write_text(md,encoding='utf8')
    return result


COMMON = {
 'project': 'Academy AI ағылшын, Python және IELTS бойынша жеке оқу процесін біріктіреді. React веб-клиенті мен Flutter мобильді клиенті FastAPI серверіне қосылады. SQLModel деректерді SQLite базасына сақтайды. Бұрынғы сабақтар, оқу жоспары, сөздік пен прогресс сақталған. Бұл жұмыста мобильді қолданбаға теорияны оқу, негізгі прогресті көру және IELTS жұмыстарын басқару ауыстырылды. Пайдаланушы санаты — жергілікті оқушы. Есімді таңдау жаңа деректер базасын немесе бөлек аккаунтты жасамайды.',
 'tech': 'Frontend: React, TypeScript, Vite. Backend: Python, FastAPI, SQLModel, SQLAlchemy, Alembic. Мобильді клиент: Flutter 3.50.1, Dart 3.14.0, Material UI. HTTP байланысы http пакетімен, тұрақты JSON кеші shared_preferences пакетімен, бірегей сұрау идентификаторы uuid пакетімен іске асырылды. Тексеру құралдары: pytest, Vitest, flutter_test және integration_test. Android SDK және Pixel 7 Pro эмуляторы қолданылды.',
 'limits': 'Мобильді нұсқа жергілікті профильге арналған. Supabase бұлттық кіруі, микрофон жазбасы, толық оқу жоспары мен сөздік қайталауы веб-нұсқада қалады. Офлайн режимде соңғы snapshot оқылады; серверлік өзгертуге байланыс қажет. Сақталмаған редактор мәтіні процесс тоқтаса қалпына келтірілмейді. Production қолтаңбасы, Play Store жариялау және физикалық телефон тексеруі орындалған деп көрсетілмейді.',
}
TOPICS={
9:'Ақпараттық жүйе жобасының мобильді архитектурасын құру және интерфейсін жобалау',
10:'Ақпараттық жүйе жобасының мобильді қосымшасын әзірлеу және функционалын іске асыру',
11:'Мобильді қосымшаны тестілеу интеграциялау және жобаны қорғау',
}
GOALS={
9:'Бұрыннан бар Academy AI жүйесін зерттеп, мобильді клиенттің үш қабатты архитектурасын анықтау, пайдаланушы әрекеттерінің ағынын және кемінде бес экранды жобалау. Дизайн бастапқы оқу тақырыбына және визуалдық стиліне сәйкес келуі керек.',
10:'Flutter және Dart арқылы жұмыс істейтін мобильді клиент құру. Қолданыстағы API мен базаны пайдаланып, IELTS жұмыстарына толық CRUD, іздеу, сүзгі, сұрыптау, енгізуді тексеру және офлайн оқуды іске асыру.',
11:'Мобильді және веб-жүйенің дұрыстығын автоматтандырылған тесттермен тексеру, ақауларды қайта өндіру және түзету, нақты нәтижелерді тіркеу және жобаны 5–7 минутта қорғауға дайындау.',
}
THEORY={
9:[
 'Presentation Layer пайдаланушының әрекетін қабылдап, күйді көрсетеді. Business Logic Layer қолданба ережесін орындайды: профильді тексеру, сүзгі, жаңарту және CRUD ретін басқару. Data Layer дерек көздерімен байланысады. Қабаттарды бөлу интерфейсті өзгерткенде SQL моделін қайта жазуды қажет етпейді және тәуелділіктерді тестте ауыстыруға мүмкіндік береді.',
 'User Flow пайдаланушының мақсатқа жету жолын көрсетеді. Wireframe экран ішіндегі блоктардың орналасуын сипаттайды. Интерактивті прототип навигацияны ерте тексеруге мүмкіндік береді, бірақ ол нақты серверлік қолданбамен тең емес. Осы жобада прототип белгіленген үлгі деректерін қолданады; Flutter нұсқасы REST API арқылы нақты дерек алады.',
 'Бейімделген мобильді интерфейсте мәтін ұзындығы, пернетақта, тар экран және қолжетімді басу аймағы ескеріледі. Карточкалар бір бағанға орналасады, контенттің максимал ені шектеледі, навигация төменгі бөлікте тұрады. Түстер бастапқы веб-клиенттің CSS айнымалыларынан алынған.'
],
10:[
 'REST API клиент пен сервер арасында HTTP және JSON арқылы келісім орнатады. Create жаңа жазба құрады, Read деректі қайтарады, Update бұрынғы жазбаны өзгертеді, Delete оны жояды. Клиенттік валидация пайдаланушыға жылдам кері байланыс береді; серверлік валидация деректердің міндетті қорғанысы болып қалады.',
 'Желі сенімсіз болуы мүмкін: сұрау серверге жетіп, жауап жоғалуы ықтимал. Сондықтан Create сұрауы алдын ала сақталған UUID арқылы қайталанады. Бір деректі екі клиент өзгерткенде revision нөмірі салыстырылады. Ескі нұсқамен жазу 409 жауабымен тоқтатылады; үнсіз жоғалтуға жол берілмейді.',
 'Кеш сервердің көшірме деректерін құрылғыда сақтайды. Бұл қолданбада SharedPreferences ішіндегі JSON snapshot қайта іске қосылғанда оқылады. Офлайн күй желілік тасымалдау қатесіне негізделеді. HTTP 422 немесе 409 логикалық қате болғандықтан интернет жоқ деген белгімен алмастырылмайды.'
],
11:[
 'Unit test жеке функцияны немесе ережені шағын тәуелділіктермен тексереді. Widget test Flutter элементтерін құрып, басу, енгізу, навигация және өлшем шектеулерін тексереді. Integration test бірнеше компоненттің бірлесе жұмыс істеуін, ал backend API test HTTP келісімі мен база нәтижесін тексереді.',
 'Test Case нақты қадам, күтілетін және фактілік нәтиже арқылы қайталануы керек. PASS нәтиже алынғанын, FAIL талап бұзылғанын, NOT RUN тексеру орындалмағанын білдіреді. SKIP тесттің сыртқы ортаға тәуелді болғанын көрсетуі мүмкін; ол PASS санына қосылмайды.',
 'Bug Report қатені қайта өндіру қадамдарын, маңыздылығын, түзету жолын және қайта тексеру нәтижесін тіркейді. Регрессиялық тексеру жаңа мүмкіндік бастапқы жүйені бұзбағанын бағалайды. Тест деректері жеке оқу базасына жазылмауы керек, сондықтан бұл жұмыста оқшауланған SQLite көшірмесі қолданылады.'
],
}
WORK={
9:[
 'Алдымен app, frontend/src, migrations, tests, scripts және README құрылымы зерттелді. API сабақтар, жоспар, сөздік, аналитика және IELTS бөлімдеріне бөлінетіні анықталды. Қолданыстағы IeltsRun моделі мобильді CRUD үшін жарамды: жаңа backend немесе жаңа негізгі кесте қажет емес.',
 'Үш қабаттың жауапкершілігі бекітілді. Негізгі жеті экран анықталды: профиль таңдау, басты бет, кітапхана, теория, IELTS Studio, редактор және профиль. Мобильді қолданба бастапқы #456C43 жасыл түсін, #F7F8FA фонын, #EAF0E3 басты карточкасын және #EFEDF9 қосымша түсін сақтайды.',
 'docs/lab9/ARCHITECTURE.md ішінде диаграмма мен User Flow дайындалды. wireframes.svg құрылымдық эскизді, prototype.html басылатын жергілікті прототипті береді. Прототипте профиль, кітапхана және черновикпен жұмыс істеу ағыны тексеріледі; нақты деректер үшін Flutter қолданбасы қолданылады.'
],
10:[
 'mobile папкасында Flutter жобасы жасалды. lib/presentation экрандарды, lib/domain күй мен валидацияны, lib/data API мен кешті қамтиды. API_BASE_URL құрастыру параметрі арқылы беріледі. Android Emulator үшін әдепкі адрес http://10.0.2.2:8017; тест сервері үшін 8027 порты беріледі.',
 'Repository алдымен сервер режимін тексереді. Жергілікті режим расталғанда прогресс, сабақтар, теория, IELTS тапсырмалары және соңғы 200 жұмыс жүктеледі. Контроллер snapshot-ты тұрақты сақтайды. Қолмен жаңарту, 30 секундтық таймер және қолданбаға қайта оралу деректерді серверден қайта оқиды.',
 'Бұрынғы create/read/save/submit маршруттары қайта пайдаланылды. Жаңа delete маршруты revision мен submitted_at мәнін тексереді. UI жою алдында растау сұрайды, сақталмаған өзгеріспен шығуды ескертеді және қате болған мәтінді көшіруге мүмкіндік береді. Сервер әрдайым нәтижені өзі есептейді.'
],
11:[
 'Алдымен бастапқы тесттер іске қосылды. Өзгерістен кейін толық backend тексеруі және веб production build қайталанды. Жаңа tests/test_mobile_api.py екі клиенттің бір база арқылы өзгерістерді көруін, жоюды, қайталанған Create сұрауын және revision қорғанысын тексереді.',
 'Flutter unit тесттері валидация, іздеу, сұрыптау, бүлінген кеш, серверлер бойынша кешті бөлу, HTTP қателері, офлайн оқу және байланыс қалпына келуін тексереді. Widget тесттері профиль формасын, бөлімдер арасындағы навигацияны, бос күйлерді және жоюдан бас тартуды тексереді.',
 '320 және 390 пиксель енінде сұрыптау мәтіні контейнерден шыққаны анықталды. DropdownButtonFormField үшін isExpanded қосылды. Қайта тестілеуде 320, 390 және 600 пиксель өлшемдері өтті. Windows-тағы кирилл жолының shader compiler қатесі сол жұмыс папкасына R: қысқа жолын тағайындау арқылы шешілді.'
],
}
PRACTICAL={
9:['FR01–FR10 талаптары: профиль таңдау, прогресс, іздеу, теория, IELTS CRUD, валидация, қате күйлері, офлайн оқу және ортақ база. Әр талап экранмен және код модулімен байланыстырылды.',
   'Навигация ағыны: профиль → басты бет → кітапхана → теория; басты бет → IELTS → редактор → сақтау немесе аяқтау. Жоюда растау тармағы бар. Байланыс жоқ кезде бұрын жүктелген мәлімет оқылады.'],
10:['Create: Writing тапсырмасын таңдап, жаңа жұмыс ашу. Read: оны тарихтан оқу. Update: мәтінді сақтап, веб-клиентпен қайта оқу. Delete: черновикті растаумен жою және API-дің 404 қайтаруын тексеру.',
    'Валидация: бос есім, есімнің 40 таңбалық шегі, эссенің 20 000 таңбалық шегі, бос мәтінді аяқтау, жауаптың 500 таңбалық шегі және ұсынылған нұсқаның дұрыстығы. UUID, revision және қосымша өрістер серверде де тексеріледі.',
    'Бос тізімге түсіндірме көрсетіледі; сұрау кезінде индикатор бар. Операция сәтті болса Snackbar көрінеді. Офлайн күйде жазу батырмалары бұғатталады. Конфликт кезінде пайдаланушы мәтінін көшіріп, сервердегі жаңа нұсқаны қайта аша алады.'],
11:['Кемінде 20 сценарий орнына 30 Test Case дайындалды. Толық алты бағандық кесте docs/lab11/TEST_CASES.csv және TEST_CASES.md файлдарында сақталған. Кестеде тексеру деңгейі мен орындалмаған жағдайдың себебі көрсетіледі.',
    'Тест сервері бастапқы базаны read-only режимде ашады және SQLite backup арқылы жеке көшірме жасайды. Негізгі .local-study/profile.db мен database.db тест жазбаларымен өзгертілмейді. Алынған XML және мәтін журналдары evidence папкасында сақталады.'],
}
CODE={
9:['final controller = StudyController(', '  AcademyRepository(client, prefs, apiBaseUrl),', ');', '// UI -> controller -> repository -> REST API', 'runApp(AcademyApp(controller: controller));'],
10:['@router.post("/runs/{run_id}/delete")', 'def delete_draft(run_id, payload, session):', '    begin_write(session)', '    run = ielts.get_run(session, run_id)', '    if run.submitted_at:', '        raise HTTPException(409, "Completed work")', '    if run.revision != payload.revision:', '        raise HTTPException(409, "Conflict")', '    session.delete(run)', '    session.commit()'],
11:['assert client.post(url + "/delete",', '    json={"revision": 0}).status_code == 409', 'assert client.post(url + "/delete",', '    json={"revision": 1}).status_code == 200', 'assert web.get(url).status_code == 404'],
}
QUESTIONS={
9:[('Үш қабат қандай міндет атқарады?','UI экранды көрсетеді, бизнес қабаты әрекет ережесін басқарады, дерек қабаты API мен кешке қатынайды.'),('Wireframe пен прототип айырмасы қандай?','Wireframe — орналасу схемасы; прототип — әрекет пен навигацияны басып көруге болатын модель.'),('Дизайн сәйкестігі қалай сақталды?','Түпнұсқа палитра, оқу тақырыбы, карточка стилі және төменгі навигация қолданылды.'),('Неге жеке мобильді папка қажет?','Flutter тәуелділігі мен Android конфигурациясы веб-клиенттен бөлек сақталады, бірақ ортақ сервер пайдаланылады.')],
10:[('CRUD қайда сақталады?','Бұрынғы SQLite базасындағы IeltsRun кестесінде.'),('UUID не үшін керек?','Жасау сұрауы қайталанса, бір операциядан екі жазба пайда болмауы үшін.'),('revision не үшін керек?','Екі клиент өзгерткен жұмыста ескі нұсқамен жазуды тоқтату үшін.'),('Офлайн режим нені сақтайды?','Соңғы прогресс, сабақ теориясы, IELTS тапсырмалары және жұмыстардың JSON snapshot-ын.'),('10.0.2.2 не білдіреді?','Android Emulator ішінен компьютердің жергілікті серверіне қатынау адресі.')],
11:[('Unit және integration айырмасы қандай?','Unit бір ережені, integration бірнеше компоненттің өзара әрекетін тексереді.'),('NOT RUN неліктен қажет?','Тексерілмеген нәтижені орындалған деп көрсетпеу үшін.'),('Қате түзелгенін қалай дәлелдеуге болады?','Бастапқы қайта өндіру сценарийін және байланысты регрессиялық тесттерді қайталау арқылы.'),('Неге жеке тест базасы керек?','Оқу прогресін тест әрекеттерінен сақтау және нәтижені қайталау үшін.'),('IELTS band score есептеле ме?','Жоқ. Объективті сұрақтар тексеріледі, ал мәтіндік жұмысқа өзіндік тексеру кеңесі беріледі.')],
}


def para(doc, text):
    p=doc.add_paragraph(text)
    p.paragraph_format.space_after=Pt(7)
    p.paragraph_format.line_spacing=1.15
    return p


def table(doc, headers, rows, widths):
    t=doc.add_table(rows=1, cols=len(headers)); t.autofit=False
    for col,width in zip(t.columns,widths): col.width=Cm(width)
    for i,value in enumerate(headers): t.rows[0].cells[i].text=value
    for row in rows:
        for cell,value in zip(t.add_row().cells,row): cell.text=str(value)
    for ri,row in enumerate(t.rows):
        trPr=row._tr.get_or_add_trPr(); noSplit=OxmlElement('w:cantSplit');trPr.append(noSplit)
        if ri==0:
            repeat=OxmlElement('w:tblHeader');trPr.append(repeat)
        for ci,cell in enumerate(row.cells):
            cell.width=Cm(widths[ci]);pr=cell._tc.get_or_add_tcPr()
            borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
            pr.append(borders)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EDF3E8');pr.append(shade)
            margins=OxmlElement('w:tcMar')
            for edge in ['top','left','bottom','right']:
                el=OxmlElement('w:'+edge);el.set(qn('w:w'),'90');el.set(qn('w:type'),'dxa');margins.append(el)
            pr.append(margins)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(4);p.paragraph_format.line_spacing=1
                for run in p.runs: run.bold=ri==0
    doc.add_paragraph().paragraph_format.space_after=Pt(3)
    return t


def image(doc, path, caption, width=16):
    if not path.exists(): return
    p=doc.add_paragraph();p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(path),width=Cm(width))
    p.alignment=1
    cap=para(doc,caption);cap.alignment=1


def build_report(lab, integration, apk, cases):
    doc=Document();s=doc.sections[0]
    s.page_width=Cm(21);s.page_height=Cm(29.7)
    s.top_margin=Cm(1.8);s.bottom_margin=Cm(1.8);s.left_margin=Cm(2.2);s.right_margin=Cm(2)
    for style in doc.styles:
        if style.type in [1,2]:
            style.font.name='Times New Roman';style.font.size=Pt(14);style.font.color.rgb=RGBColor(0,0,0)
            style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Times New Roman')
            for border in list(style.element.iter(qn('w:pBdr'))):
                border.getparent().remove(border)
    for name in ['Title','Heading 1','Heading 2']:
        doc.styles[name].font.bold=True
        doc.styles[name].paragraph_format.space_before=Pt(12)
        doc.styles[name].paragraph_format.space_after=Pt(7)
    doc.core_properties.title=f'Academy AI зертханалық жұмыс {lab}'
    doc.core_properties.subject=TOPICS[lab]
    doc.core_properties.author='Academy AI'
    doc.add_paragraph(f'Academy AI зертханалық жұмыс {lab}',style='Title')
    para(doc,'Орындау күні: 2026 жылғы 26 қараша')
    para(doc,'Бұл есеп қолданыстағы Academy AI жүйесінің мобильді бөлігін жобалау, әзірлеу және тексеру нәтижесін сипаттайды. Бастапқы веб-қосымша мен оқу базасы сақталды. Қолданба Flutter арқылы іске асырылып, бұрынғы FastAPI интерфейсіне қосылды.')
    headings=['Жұмыстың тақырыбы','Жұмыстың мақсаты','Теориялық бөлім','Жобаның сипаттамасы','Қолданылған технологиялар','Жұмыстың орындалу барысы','Практикалық тапсырмалар','Бағдарламалық код','Архитектуралық схемалар','Скриншоттар','Орындалған тапсырмалар кестесі','Бақылау сұрақтары және жауаптары','Қорытынды']
    for idx,title in enumerate(headings,1):
        doc.add_heading(f'{idx} {title}',level=1)
        if idx==1: para(doc,TOPICS[lab]+'.')
        elif idx==2: para(doc,GOALS[lab])
        elif idx==3:
            for p in THEORY[lab]: para(doc,p)
        elif idx==4: para(doc,COMMON['project'])
        elif idx==5: para(doc,COMMON['tech'])
        elif idx==6:
            for p in WORK[lab]:para(doc,p)
        elif idx==7:
            for p in PRACTICAL[lab]:para(doc,p)
            if lab==11:
                para(doc,'Нақты автоматтандырылған нәтижелер: backend 173 PASS және 62 SKIP; frontend 59 PASS; Flutter unit/widget 16 PASS. Android интеграциясы: '+('PASS.' if integration else 'NOT RUN, орындалу журналы аяқталмаған.'))
                table(doc,['Топ','Нәтиже'], [('Backend API','173 PASS, 62 SKIP'),('Frontend','59 PASS және production build'),('Flutter','16 PASS және analyze'),('Android integration','PASS' if integration else 'NOT RUN'),('APK','Жиналды' if apk else 'Жиналмады')],[9,7])
        elif idx==8:
            para(doc,'Төмендегі үзінді негізгі әрекетті түсіндіреді. Толық орындалатын код жобадағы тиісті файлда сақталған; қысқартылған үзінді жаңа тәуелсіз іске асыру емес.')
            p=doc.add_paragraph();p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(8)
            p.add_run('\n'.join(CODE[lab]))
            para(doc,'Код көзі: '+{9:'mobile/lib/main.dart және domain/study_controller.dart.',10:'app/routers/ielts.py, app/ielts_schemas.py.',11:'tests/test_mobile_api.py және mobile/test/app_test.dart.'}[lab])
        elif idx==9:
            image(doc,DOCS/'lab9/architecture.png','1 сурет — Academy AI клиенттері мен ортақ серверінің үш қабатты байланысы')
            para(doc,'Пайдаланушы әрекетінің негізгі тізбегі: профиль таңдау → басты бет → кітапхана немесе IELTS Studio → теория немесе редактор → сақтау → ортақ тарих. Жою тармағы растаумен аяқталады. Толық User Flow және жеті экранның wireframe схемасы docs/lab9 ішінде берілген.')
        elif idx==10:
            groups={9:[('02-home','03-library')],10:[('01-profile-choice','02-home'),('03-library','04-lesson'),('05-studio','06-editor'),('07-saved-draft','09-profile')],11:[('08-delete-confirmation','10-offline')]}
            labels={'01-profile-choice':'Профиль таңдау','02-home':'Басты бет','03-library':'Кітапхана','04-lesson':'Сабақ теориясы','05-studio':'IELTS Studio','06-editor':'Редактор','07-saved-draft':'Сақталған черновик','08-delete-confirmation':'Жоюды растау','09-profile':'Профиль','10-offline':'Офлайн оқу'}
            found=False
            for pair in groups[lab]:
                paths=[SCREENSHOTS/f'{n}.png' for n in pair]
                if not all(p.exists() for p in paths):continue
                found=True
                # Pair real screenshots in one figure without editing their UI content.
                images=[Image.open(p).convert('RGB') for p in paths]
                h=1100; resized=[im.resize((int(im.width*h/im.height),h)) for im in images]
                canvas=Image.new('RGB',(sum(i.width for i in resized)+30,h),'white')
                x=0
                for im in resized:canvas.paste(im,(x,0));x+=im.width+30
                path=DOCS/f'lab{lab}'/f'figure-{pair[0]}.png';canvas.save(path)
                image(doc,path,'Нақты Android экрандары — '+' және '.join(labels[n] for n in pair),width=14)
            if not found:para(doc,'Android қолданбасының нақты скриншоттары алынбады. Прототип суреті жұмыс істейтін қолданбаның скриншоты ретінде көрсетілмейді. Шектеу тест нәтижесінде белгіленген.')
        elif idx==11:
            requirements={9:[('Үш қабат','Орындалды'),('User Flow және wireframe','Орындалды'),('Жеті экранның жобасы','Орындалды'),('Интерактивті прототип','Орындалды'),('Біртұтас палитра','Орындалды'),('Функционалдық талаптар','Орындалды')],10:[('Flutter және Dart','Орындалды'),('CRUD және навигация','Орындалды'),('Іздеу сүзгі сұрыптау','Орындалды'),('Бес және одан көп валидация','Орындалды'),('Ортақ API және SQLite','Орындалды'),('Тұрақты офлайн кеш','Орындалды'),('Android APK','Орындалды' if apk else 'Ішінара орындалды')],11:[('30 тест сценарийі','Орындалды'),('Unit және Widget тесттері','Орындалды'),('Backend API тесттері','Орындалды'),('Android integration','Орындалды' if integration else 'Ішінара орындалды'),('Қате есебі және қайта тест','Орындалды'),('Нақты скриншоттар','Орындалды' if integration else 'Орындалмады'),('Физикалық құрылғы','Орындалмады')]}
            table(doc,['№','Талап','Күйі'],[(i,req,status)for i,(req,status) in enumerate(requirements[lab],1)],[1.2,8.5,6.3])
            para(doc,COMMON['limits'])
        elif idx==12:
            for q,a in QUESTIONS[lab]:
                p=para(doc,q);p.runs[0].bold=True;para(doc,a)
            para(doc,'Бастапқы тапсырмада дайын бақылау сұрақтарының жеке тізімі берілмеген. Бұл сұрақтар зертханалық жұмыстың тақырыбы мен орындалған кодына сәйкес дайындалды.')
        else:
            para(doc,{9:'Academy AI мобильді клиентінің архитектурасы мен интерфейсі жобаланды. Үш қабат, он функционалдық талап, жеті экран, User Flow, wireframe және интерактивті прототип дайын. Жобалау шешімдері бастапқы жүйемен сәйкестікті және тестілеуге ыңғайлы құрылымды қамтамасыз етеді.',10:'Academy AI үшін жергілікті профильге бағытталған Flutter клиенті жасалды. Ол бұрынғы API арқылы IELTS жұмыстарын басқарады, оқу теориясын және прогресті көрсетеді. UUID мен revision бірлескен жұмыста деректердің жоғалу қаупін азайтады. Тұрақты кеш интернетсіз оқуға мүмкіндік береді.',11:'Тексерулер бастапқы веб және backend функционалының сақталғанын растады. Тар экрандағы нақты ақау түзетіліп, қайта тексерілді. Автоматтандырылған нәтижелер, орындау шектеулері және қорғау сценарийі жеке файлдарда тіркелді.'}[lab])
            para(doc,'Қайта іске қосу командалары README.md және mobile/README.md ішінде. Талаптардың толық дәлел картасы REQUIREMENTS_CHECKLIST.md файлында, қорғау мәтіні DEFENSE_MOBILE.md файлында сақталған.')
    for p in doc.paragraphs:
        for run in p.runs:run.font.name='Times New Roman';run.font.size=Pt(14);run.font.color.rgb=RGBColor(0,0,0)
    doc.save(DOCS/f'lab{lab}'/f'Lab_{lab}.docx')


def main():
    for lab in [9,10,11]:(DOCS/f'lab{lab}').mkdir(parents=True,exist_ok=True)
    EVIDENCE.mkdir(exist_ok=True)
    marker=EVIDENCE/'integration-success.json'
    integration=marker.exists() and json.loads(marker.read_text()).get('passed') is True
    apk=(ROOT/'mobile/build/app/outputs/flutter-apk/app-debug.apk').exists()
    diagram();wireframes();cases=testcases(integration)
    for lab in [9,10,11]:build_report(lab,integration,apk,cases)
    print(json.dumps({'reports':[f'docs/lab{x}/Lab_{x}.docx'for x in [9,10,11]],'integration':integration,'apk':apk}))


if __name__=='__main__':main()
