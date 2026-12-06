# rocket bench app

- Framework: rocket 0.5.4 (log level off, release config)
- DB layer: sqlx 0.9 (runtime-tokio, postgres, sqlite), enum Db { Pg(PgPool), Sqlite(SqlitePool) } chosen from DATABASE_URL prefix; pools max=min=16; sqlite opened read-only. Plain parameterized queries via query_as + FromRow, no ORM.
- Deviations: none from spec. Package is named bench-rocket (binary still `rocket`) to avoid clashing with the dependency name.
- Release profile: opt-level=3, lto=thin, codegen-units=1; no logging/middleware.

## pg (port 9205)
```
$ curl -si localhost:9205/plaintext
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Hello, World!
$ curl -si localhost:9205/json
HTTP/1.1 200 OK
content-type: application/json
{"message":"Hello, World!"}
$ curl -si localhost:9205/db/post/1
HTTP/1.1 200 OK
content-type: application/json
{"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor aliqua ut ipsum lorem dolor adipiscing elit dolore lorem magna adipiscing magna ut elit labore aliqua sed lorem consectetur ut eiusmod
$ curl -si localhost:9205/db/post/99999
HTTP/1.1 404 Not Found
content-type: text/html; charset=utf-8
<!DOCTYPE html>
$ curl -si localhost:9205/db/posts?page=2
HTTP/1.1 200 OK
content-type: application/json
[{"id":9980,"author_id":3,"title":"Ipsum Dolore Eiusmod Sit Ut Tempor","body":"amet sit amet aliqua consectetur ipsum incididunt magna et sit lorem incididunt lorem sed do adipiscing ut sed consectetur sit sit magna sit 
$ curl -si localhost:9205/db/posts
HTTP/1.1 200 OK
content-type: application/json
[{"id":10000,"author_id":16,"title":"Et Sit Dolor Consectetur Labore Sit","body":"adipiscing incididunt eiusmod eiusmod adipiscing ipsum incididunt incididunt labore eiusmod dolore magna adipiscing magna tempor eiusmod e
page2 count/first/last id: 20 9980 9961
```
## sq (port 9206)
```
$ curl -si localhost:9206/plaintext
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Hello, World!
$ curl -si localhost:9206/json
HTTP/1.1 200 OK
content-type: application/json
{"message":"Hello, World!"}
$ curl -si localhost:9206/db/post/1
HTTP/1.1 200 OK
content-type: application/json
{"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor aliqua ut ipsum lorem dolor adipiscing elit dolore lorem magna adipiscing magna ut elit labore aliqua sed lorem consectetur ut eiusmod
$ curl -si localhost:9206/db/post/99999
HTTP/1.1 404 Not Found
content-type: text/html; charset=utf-8
<!DOCTYPE html>
$ curl -si localhost:9206/db/posts?page=2
HTTP/1.1 200 OK
content-type: application/json
[{"id":9980,"author_id":3,"title":"Ipsum Dolore Eiusmod Sit Ut Tempor","body":"amet sit amet aliqua consectetur ipsum incididunt magna et sit lorem incididunt lorem sed do adipiscing ut sed consectetur sit sit magna sit 
$ curl -si localhost:9206/db/posts
HTTP/1.1 200 OK
content-type: application/json
[{"id":10000,"author_id":16,"title":"Et Sit Dolor Consectetur Labore Sit","body":"adipiscing incididunt eiusmod eiusmod adipiscing ipsum incididunt incididunt labore eiusmod dolore magna adipiscing magna tempor eiusmod e
page2 count/first/last id: 20 9980 9961
```
