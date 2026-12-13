// Генерация документов проекта (.docx) для файлового архива
// Запуск: node make_docs.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, AlignmentType, ImageRun, LevelFormat, PageBreak, Footer, PageNumber,
} = require("docx");

const OUT = path.join(__dirname, "..", "archive_files");
const IMG = OUT;
const FONT = "Times New Roman";
const STUDENT = "Скворцова Анастасия Дмитриевна";
const GROUP = "НБИбд-01-24";

const styles = {
  default: { document: { run: { font: FONT, size: 28 }, paragraph: { spacing: { line: 360, lineRule: "auto" } } } },
  paragraphStyles: [
    { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { font: FONT, size: 32, bold: true },
      paragraph: { spacing: { before: 360, after: 240 }, keepNext: true, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { font: FONT, size: 28, bold: true },
      paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
  ],
};
const numbering = { config: [
  { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
  { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
]};

const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const P = (t) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, indent: { firstLine: 709 },
  children: [new TextRun(t)] });
const B = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, children: [new TextRun(t)] });
const N = (t, inst) => new Paragraph({ numbering: { reference: "num", level: 0, instance: inst || 1 }, children: [new TextRun(t)] });
const CAP = (t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
  children: [new TextRun({ text: t, size: 24 })] });
const TCAP = (t) => new Paragraph({ keepNext: true, spacing: { before: 200 }, children: [new TextRun({ text: t, size: 24 })] });

const TOTAL = 9355; // ширина текста A4 при полях 30/15 мм
function table(head, rows, widths) {
  const sum = widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round(x * TOTAL / sum));
  w[w.length - 1] += TOTAL - w.reduce((a, b) => a + b, 0);
  const cell = (t, i, header) => new TableCell({
    width: { size: w[i], type: WidthType.DXA },
    shading: header ? { type: ShadingType.CLEAR, fill: "F4ECD9", color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({ spacing: { line: 240 }, children: [new TextRun({ text: String(t), size: 22, bold: header })] })],
  });
  return new Table({
    width: { size: TOTAL, type: WidthType.DXA }, columnWidths: w,
    rows: [new TableRow({ tableHeader: true, children: head.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new TableRow({ children: r.map((t, i) => cell(t, i, false)) }))],
  });
}
function img(file, widthPx) {
  const data = fs.readFileSync(path.join(IMG, file));
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  let width = widthPx || 600;
  if (h * width / w > 760) width = Math.round(760 * w / h);   // не выше страницы
  return new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { line: 240, lineRule: "auto" },
    children: [new ImageRun({ type: "png", data, transformation: { width, height: Math.round(h * width / w) } })] });
}
function title(name) {
  const c = (t, opts = {}) => new Paragraph({ alignment: AlignmentType.CENTER, ...opts, children: [new TextRun({ text: t, ...(opts.run || {}) })] });
  return [
    c("Российский университет дружбы народов имени Патриса Лумумбы"),
    c("Факультет физико-математических и естественных наук", { spacing: { after: 2400 } }),
    c(name, { run: { bold: true, size: 32 } }),
    c("АИС «Сияние» — интернет-магазин косметики", { spacing: { after: 2400 } }),
    new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun("Выполнила: " + STUDENT)] }),
    new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 2400 }, children: [new TextRun("Группа: " + GROUP)] }),
    c("Москва, 2026"),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}
async function save(file, name, body) {
  const doc = new Document({ styles, numbering, sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: 1134, bottom: 1134, left: 1701, right: 850 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
    children: [...title(name), ...body] }] });
  fs.writeFileSync(path.join(OUT, file), await Packer.toBuffer(doc));
  console.log("ok", file);
}

// ---------------- Техническое задание ----------------
const tz = [
  H1("1. Общие сведения"),
  P("Полное наименование: автоматизированная информационная система «Сияние» — интернет-магазин косметики и парфюмерии. Краткое наименование: АИС «Сияние»."),
  P("Основание для разработки: индивидуальное задание по дисциплине «Управление проектами разработки информационных систем». Заказчик (условный): магазин косметики «Сияние». Исполнитель: " + STUDENT + ", группа " + GROUP + "."),
  H1("2. Назначение и цели создания системы"),
  P("Система предназначена для продажи косметики и парфюмерии через сайт: ведения каталога и остатков, приёма заказов от покупателей, обработки заказов менеджерами и получения отчётов о продажах."),
  P("Цели: продавать без звонков и переписки; не продавать товар, которого нет на складе; видеть выручку, популярные товары и заканчивающиеся остатки; защитить персональные данные покупателей."),
  H1("3. Характеристика объекта автоматизации"),
  P("Объект — небольшой магазин косметики с ассортиментом из нескольких десятков брендов и пяти категорий (уход за лицом, макияж, парфюмерия, уход за телом, уход за волосами). Заказ содержит несколько товаров и проходит этапы: новый → собирается → передан в доставку → выдан; заказ может быть отменён. Обрабатываются персональные данные: ФИО, телефон, адрес доставки."),
  H1("4. Требования к системе"),
  H2("4.1. Требования к функциям"),
  table(["Код", "Требование", "Роль"], [
    ["ФТ-1", "Вход, выход, тайм-аут сессии 20 минут", "Все"],
    ["ФТ-2", "Блокировка входа на 5 минут после 5 неудачных попыток", "Все"],
    ["ФТ-3", "Создание, изменение, отключение, удаление учётных записей; поиск", "Администратор"],
    ["ФТ-4", "5 отчётов и выгрузка в CSV", "Администратор"],
    ["ФТ-5", "Поиск товаров, фильтры по категории, бренду, цене, наличию", "Покупатель, менеджер"],
    ["ФТ-6", "Корзина с проверкой остатков", "Покупатель"],
    ["ФТ-7", "Оформление заказа одной транзакцией со списанием остатков", "Покупатель"],
    ["ФТ-8", "Отмена своего нового заказа с возвратом товара на склад", "Покупатель"],
    ["ФТ-9", "Добавление, изменение, удаление товаров и остатков", "Менеджер"],
    ["ФТ-10", "Смена статуса заказа по разрешённым переходам", "Менеджер"],
  ], [1, 5, 2]),
  H2("4.2. Требования к надёжности"),
  P("Целостность данных обеспечивается ограничениями БД (первичные и внешние ключи, UNIQUE, CHECK: остаток не меньше нуля, цена больше нуля). Оформление заказа выполняется одной транзакцией. Удаление товаров, которые есть в заказах, запрещено. Резервная копия базы создаётся ежедневно."),
  H2("4.3. Требования к безопасности"),
  B("Пароли хранятся только в виде хеша PBKDF2-SHA256 с солью (600 000 итераций)."),
  B("Телефоны и адреса доставки хранятся в зашифрованном виде (AES-256-GCM), ключ хранится отдельно от БД."),
  B("Передача данных по HTTPS (TLS 1.2 и выше)."),
  B("Проверка прав на сервере при каждом запросе; CSRF-токены; Content-Security-Policy; параметризованные SQL-запросы."),
  B("Сессия: криптостойкий идентификатор, обновление после входа, cookie HttpOnly, Secure, SameSite."),
  H2("4.4. Требования к интерфейсу"),
  P("Три страницы с единой шапкой (название системы, ФИО студента, группа, номер темы) и единым меню. Адаптивная вёрстка от 320 px. Работа в Chrome и Firefox. Сообщения об ошибках на русском языке."),
  H2("4.5. Требования к программному обеспечению"),
  P("Сервер: Python 3.10+, Flask 3, cryptography, SQLite 3. Клиент: любой современный браузер."),
  H1("5. Стадии и этапы разработки"),
  table(["№", "Этап", "Результат"], [
    ["1", "Анализ предметной области", "Описание области, анализ аналогов"],
    ["2", "Техническое задание", "Настоящий документ"],
    ["3", "Проектирование", "UML, BPMN, DFD, ER-модель, архитектура"],
    ["4", "Реализация", "База данных, веб-сайт, защита"],
    ["5", "Тестирование", "Протокол тестирования"],
    ["6", "Ввод в действие", "Размещение на хостинге, документация"],
  ], [1, 4, 5]),
  H1("6. Порядок контроля и приёмки"),
  P("Приёмка проводится демонстрацией работы системы под тремя ролями и проверкой выполнения тестовых сценариев (страница 2 сайта, раздел «Тестирование»)."),
];

// ---------------- Руководство пользователя ----------------
const ug = [
  H1("1. Назначение"),
  P("АИС «Сияние» — интернет-магазин косметики. Покупатель выбирает товары и оформляет заказ, менеджер ведёт каталог и обрабатывает заказы, администратор управляет пользователями и получает отчёты."),
  H1("2. Вход в систему"),
  N("Откройте адрес сайта в браузере (Chrome, Firefox или Edge).", 1),
  N("На главной странице введите логин и пароль в форме «Вход в систему».", 1),
  N("Нажмите «Войти». При ошибке появится сообщение красным цветом.", 1),
  P("После 5 неверных попыток вход блокируется на 5 минут. Если 20 минут ничего не делать, сессия закроется и нужно будет войти снова. Для выхода нажмите «Выход» в меню."),
  img("screen_1_main.png", 560), CAP("Рисунок 1 — Главная страница и форма входа"),
  img("screen_2_login_error.png", 560), CAP("Рисунок 2 — Сообщение о неверном логине или пароле"),
  H1("3. Работа покупателя"),
  N("В блоке «Каталог» введите название или бренд, выберите категорию, бренд, максимальную цену, при необходимости отметьте «только в наличии» и нажмите «Найти».", 2),
  N("В карточке товара укажите количество и нажмите «В корзину». Больше, чем есть на складе, добавить нельзя.", 2),
  N("В блоке «Корзина» можно изменить количество (0 — удалить товар) и нажать «Обновить».", 2),
  N("Введите адрес доставки и нажмите «Оформить заказ». Заказ появится в блоке «Мои заказы».", 2),
  N("Пока заказ в статусе «новый», его можно отменить кнопкой «Отменить заказ».", 2),
  img("screen_4_client.png", 420), CAP("Рисунок 3 — Каталог, корзина и заказы покупателя"),
  H1("4. Работа менеджера"),
  N("Блок «Заказы»: выберите статус и нажмите «Показать». У каждого заказа видны покупатель, телефон, адрес и состав.", 3),
  N("Кнопки «→ собирается», «→ передан в доставку», «→ выдан» переводят заказ на следующий этап. «→ отменён» отменяет заказ и возвращает товар на склад.", 3),
  N("Блок «Товары и остатки»: поиск и фильтры, «+ Добавить товар», «Изменить», «Удалить». Остаток меньше 5 выделен красным.", 3),
  img("screen_5_manager.png", 420), CAP("Рисунок 4 — Рабочее место менеджера"),
  H1("5. Страницы «Описание системы» и «Файловый архив»"),
  P("После входа в меню появляются ссылки «2. Описание системы» (вся проектная документация с оглавлением) и «3. Файловый архив» (диаграммы, документы, SQL-скрипты и исходный код со ссылками «Открыть» и «Скачать»)."),
  img("screen_7_archive.png", 520), CAP("Рисунок 5 — Файловый архив"),
];

// ---------------- Руководство администратора ----------------
const ag = [
  H1("1. Работа в системе под ролью «Администратор»"),
  N("Войдите под учётной записью администратора (тестовая: admin / Admin2026).", 1),
  N("Блок «Пользователи»: поиск по логину или ФИО, фильтр по роли; кнопка «+ Создать учётную запись». Пароль — не менее 8 символов, заглавные и строчные буквы и цифра. Телефон — в формате +7 999 123-45-67.", 1),
  N("«Изменить» — изменить ФИО, телефон или задать новый пароль. «Отключить» — запретить вход без удаления данных. «Удалить» — только для пользователей без заказов.", 1),
  N("Блок «Отчёты»: 5 отчётов, у каждого кнопка «Скачать CSV» (открывается в Excel).", 1),
  img("screen_3_admin.png", 420), CAP("Рисунок 1 — Рабочее место администратора"),
  H1("2. Установка на своём компьютере"),
  N("Установите Python 3.10 или новее (python.org, при установке отметьте «Add Python to PATH»).", 2),
  N("Распакуйте архив проекта в папку, например C:\\shop.", 2),
  N("Откройте командную строку в этой папке и выполните: pip install -r requirements.txt", 2),
  N("Создайте базу: python init_db.py", 2),
  N("Создайте сертификат для HTTPS: python gen_cert.py", 2),
  N("Запустите сайт: python app.py и откройте https://localhost:5000 (браузер предупредит о самоподписанном сертификате — нажмите «Дополнительно» → «Перейти»).", 2),
  H1("3. Размещение на хостинге PythonAnywhere"),
  N("Зарегистрируйтесь на pythonanywhere.com (бесплатный тариф Beginner).", 3),
  N("Files → Upload a file: загрузите shop_source.zip. Откройте Bash console и выполните: unzip shop_source.zip -d shop", 3),
  N("В консоли: cd shop && pip install --user -r requirements.txt && python init_db.py", 3),
  N("Web → Add a new web app → Manual configuration → Python 3.10. В поле Source code укажите /home/ВАШ_ЛОГИН/shop.", 3),
  N("Откройте WSGI configuration file, удалите всё и вставьте содержимое файла wsgi_pythonanywhere.py, заменив ВАШ_ЛОГИН.", 3),
  N("В разделе Static files добавьте: URL /static/ → каталог /home/ВАШ_ЛОГИН/shop/static", 3),
  N("Включите Force HTTPS и нажмите Reload. Сайт доступен по адресу https://ВАШ_ЛОГИН.pythonanywhere.com", 3),
  H1("4. Настройка"),
  table(["Параметр", "Где", "Значение по умолчанию"], [
    ["ФИО, группа, номер темы", "app.py, словарь SITE", "Скворцова А. Д., НБИбд-01-24"],
    ["Тайм-аут сессии", "app.py, SESSION_MINUTES", "20 минут"],
    ["Число попыток входа / блокировка", "MAX_ATTEMPTS, LOCK_MINUTES", "5 попыток / 5 минут"],
    ["Порог «мало на складе»", "LOW_STOCK", "5 шт."],
    ["Ключ шифрования", "переменная SHOP_KEY или instance/secret.key", "создаётся автоматически"],
    ["Работа без HTTPS (только для проверки)", "переменная SHOP_HTTP=1", "выключено"],
  ], [3, 4, 3]),
  H1("5. Резервное копирование и восстановление"),
  P("Копировать нужно: базу instance/shop.db, ключ instance/secret.key (хранить отдельно от копий базы!) и папку archive_files."),
  P("На PythonAnywhere: вкладка Tasks → Scheduled task, ежедневно в 03:00, команда:"),
  P("cd ~/shop && mkdir -p backups && sqlite3 instance/shop.db \".backup backups/shop_$(date +%F).db\" && ls -t backups/*.db | tail -n +8 | xargs -r rm"),
  P("Команда делает копию без остановки сайта и хранит последние 7 копий. Раз в неделю скачивайте последнюю копию на свой компьютер (правило 3–2–1)."),
  P("Восстановление: заменить instance/shop.db файлом из backups, нажать Reload на вкладке Web, проверить вход, заказы и отчёты. Если ключ secret.key утерян, телефоны и адреса расшифровать нельзя — поэтому ключ обязательно хранится в копии."),
];

// ---------------- Описание БД и модулей ----------------
const db = [
  H1("1. Структура базы данных"),
  P("СУБД SQLite, файл instance/shop.db. Схема находится в sql/schema.sql, тестовые данные — sql/seed.sql (13 пользователей, 5 категорий, 10 брендов, 20 товаров, 30 заказов)."),
  img("16_er.png", 600), CAP("Рисунок 1 — ER-диаграмма"),
  table(["Таблица", "Назначение", "Ключи"], [
    ["roles", "Справочник ролей", "PK id; UNIQUE code"],
    ["users", "Учётные записи (хеш пароля, зашифрованный телефон, счётчик попыток)", "PK id; UNIQUE login; FK role_id"],
    ["categories", "Категории товаров", "PK id; UNIQUE name"],
    ["brands", "Бренды и страна", "PK id; UNIQUE name"],
    ["products", "Товары: цена, остаток, объём", "PK id; FK brand_id, category_id; UNIQUE (name, brand_id)"],
    ["orders", "Заказы: дата, зашифрованный адрес, статус", "PK id; FK client_id"],
    ["order_items", "Состав заказа, цена на момент заказа", "PK (order_id, product_id)"],
    ["cart_items", "Корзина покупателя", "PK (client_id, product_id)"],
    ["sessions", "Серверные сессии и CSRF-токены", "PK id; FK user_id"],
  ], [2, 5, 3]),
  H1("2. Программные модули"),
  table(["Файл", "Назначение"], [
    ["app.py", "Веб-приложение Flask: маршруты трёх страниц, вход/выход, сессии, CSRF, проверка ролей, функции администратора, покупателя и менеджера, отчёты, выдача файлов, страницы ошибок, заголовки безопасности"],
    ["crypto_utils.py", "hash_password / check_password (PBKDF2), encrypt / decrypt (AES-256-GCM), load_key (схема хранения ключа), new_token (secrets)"],
    ["init_db.py", "Создание базы по schema.sql и заполнение тестовыми данными"],
    ["archive_list.py", "Список файлов страницы 3 (белый список для скачивания)"],
    ["gen_cert.py", "Самоподписанный сертификат для локального HTTPS"],
    ["tests.py", "Автоматические тесты, результаты выводятся на страницу 2"],
    ["templates/*.html", "Шаблоны Jinja2: base (шапка, меню), index (страница 1 и демо), about (страница 2), archive (страница 3), error"],
    ["static/style.css, main.js", "Общий стиль и адаптивность; проверка форм в браузере"],
    ["diagrams/make_diagrams.py", "Построение всех диаграмм (Graphviz, matplotlib)"],
  ], [3, 7]),
  H1("3. Основные маршруты"),
  table(["Маршрут", "Метод", "Доступ", "Действие"], [
    ["/", "GET", "все", "Страница 1, после входа — демо роли"],
    ["/login, /logout", "POST", "все", "Вход и выход"],
    ["/about", "GET", "после входа", "Страница 2"],
    ["/archive", "GET", "после входа", "Страница 3"],
    ["/files/<имя>", "GET", "после входа", "Выдача файла архива"],
    ["/admin/user/...", "POST", "admin", "Создать, изменить, отключить, удалить"],
    ["/admin/report/<n>.csv", "GET", "admin", "Отчёт в CSV"],
    ["/cart/add, /cart/update", "POST", "client", "Корзина"],
    ["/order/create, /order/<id>/cancel", "POST", "client", "Оформить, отменить заказ"],
    ["/manager/product/...", "POST", "manager", "Добавить, изменить, удалить товар"],
    ["/manager/order/<id>/status", "POST", "manager", "Сменить статус заказа"],
  ], [3, 1, 2, 4]),
];

(async () => {
  await save("TZ_Siyanie.docx", "ТЕХНИЧЕСКОЕ ЗАДАНИЕ", tz);
  await save("User_Guide.docx", "РУКОВОДСТВО ПОЛЬЗОВАТЕЛЯ", ug);
  await save("Admin_Guide.docx", "РУКОВОДСТВО АДМИНИСТРАТОРА", ag);
  await save("DB_and_Modules.docx", "ОПИСАНИЕ СТРУКТУРЫ БД И ПРОГРАММНЫХ МОДУЛЕЙ", db);
})();
