\encoding UTF8

SET search_path TO library;

TRUNCATE TABLE library.borrow_records, library.books, library.readers RESTART IDENTITY CASCADE;

INSERT INTO library.books (title, author, price, stock) VALUES
    ('活着',                     '余华',   39.50, 5),
    ('三体',                     '刘慈欣', 58.00, 3),
    ('Python 编程：从入门到实践', 'Eric Matthes', 89.00, 2),
    ('数据库系统概念',            'Silberschatz', 128.00, 1);

INSERT INTO library.readers (name, phone) VALUES
    ('张三', '13800000001'),
    ('李四', '13800000002'),
    ('王五', '13800000003');

INSERT INTO library.borrow_records (book_id, reader_id, borrow_date, return_date) VALUES
    (1, 1, DATE '2026-12-01', DATE '2026-12-08'),
    (2, 2, DATE '2026-12-03', DATE '2026-12-13'),
    (3, 1, DATE '2026-12-10', NULL),
    (1, 3, DATE '2026-12-15', NULL);
