\encoding UTF8

SELECT nspname AS schema_name
FROM pg_namespace
WHERE nspname NOT LIKE 'pg_%' AND nspname <> 'information_schema'
ORDER BY 1;

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'library'
ORDER BY 1;

SELECT
    b.title,
    r.name,
    br.borrow_date,
    COALESCE(br.return_date::text, '未归还') AS return_date
FROM library.borrow_records br
JOIN library.books   b ON b.book_id   = br.book_id
JOIN library.readers r ON r.reader_id = br.reader_id
ORDER BY br.record_id;

SELECT b.title, COUNT(br.record_id) AS borrow_times
FROM library.books b
LEFT JOIN library.borrow_records br ON br.book_id = b.book_id
GROUP BY b.book_id, b.title
ORDER BY borrow_times DESC, b.book_id;
