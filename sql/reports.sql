-- АИС «Сияние»: запросы отчётов (те же, что в app.py, словарь REPORTS)

-- Отчёт 1. Выручка по категориям (выданные заказы)
SELECT c.name, COUNT(DISTINCT o.id), SUM(oi.quantity), SUM(oi.quantity * oi.price) FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id JOIN categories c ON c.id = p.category_id WHERE o.status = 'выдан' GROUP BY c.id ORDER BY 4 DESC;

-- Отчёт 2. Топ-10 товаров по продажам (кроме отменённых)
SELECT p.name, b.name, SUM(oi.quantity), SUM(oi.quantity * oi.price) FROM order_items oi JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id JOIN brands b ON b.id = p.brand_id WHERE o.status <> 'отменён' GROUP BY p.id ORDER BY 3 DESC, 4 DESC LIMIT 10;

-- Отчёт 3. Заказы по статусам
SELECT o.status, COUNT(DISTINCT o.id), SUM(oi.quantity * oi.price) FROM orders o JOIN order_items oi ON oi.order_id = o.id GROUP BY o.status ORDER BY 2 DESC;

-- Отчёт 4. Товары с малым остатком (меньше 5 шт.)
SELECT p.name, b.name, c.name, p.stock FROM products p JOIN brands b ON b.id = p.brand_id JOIN categories c ON c.id = p.category_id WHERE p.stock < 5 ORDER BY p.stock;

-- Отчёт 5. Лучшие покупатели (топ-5 по сумме выданных заказов)
SELECT u.full_name, COUNT(DISTINCT o.id), SUM(oi.quantity * oi.price) FROM orders o JOIN users u ON u.id = o.client_id JOIN order_items oi ON oi.order_id = o.id WHERE o.status = 'выдан' GROUP BY u.id ORDER BY 3 DESC LIMIT 5;

