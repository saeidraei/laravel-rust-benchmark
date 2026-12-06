# axum bench app

- Framework: axum 0.8.9 + tokio 1.54.1
- DB layer: sqlx 0.9 (runtime-tokio, postgres, sqlite), enum Db { Pg(PgPool), Sqlite(SqlitePool) } chosen from DATABASE_URL prefix; pools max=min=16; sqlite opened read-only. Plain parameterized queries via query_as + FromRow, no ORM.
- Deviations: none from spec. Package is named bench-axum (binary still `axum`) to avoid clashing with the dependency name.
- Release profile: opt-level=3, lto=thin, codegen-units=1; no logging/middleware.

## pg (port 9201)
```
$ curl -si localhost:9201/plaintext
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Hello, World!
$ curl -si localhost:9201/json
HTTP/1.1 200 OK
content-type: application/json
{"message":"Hello, World!"}
$ curl -si localhost:9201/db/post/1
HTTP/1.1 200 OK
content-type: application/json
{"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor aliqua ut ipsum lorem dolor adipiscing elit dolore lorem magna adipiscing magna ut elit labore aliqua sed lorem consectetur ut eiusmod
$ curl -si localhost:9201/db/post/99999
HTTP/1.1 404 Not Found
$ curl -si localhost:9201/db/posts?page=2
HTTP/1.1 200 OK
content-type: application/json
[{"id":9980,"author_id":3,"title":"Ipsum Dolore Eiusmod Sit Ut Tempor","body":"amet sit amet aliqua consectetur ipsum incididunt magna et sit lorem incididunt lorem sed do adipiscing ut sed consectetur sit sit magna sit 
$ curl -si localhost:9201/db/posts
HTTP/1.1 200 OK
content-type: application/json
[{"id":10000,"author_id":16,"title":"Et Sit Dolor Consectetur Labore Sit","body":"adipiscing incididunt eiusmod eiusmod adipiscing ipsum incididunt incididunt labore eiusmod dolore magna adipiscing magna tempor eiusmod e
page2 count/first/last id: 20 9980 9961
```
## sq (port 9202)
```
$ curl -si localhost:9202/plaintext
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Hello, World!
$ curl -si localhost:9202/json
HTTP/1.1 200 OK
content-type: application/json
{"message":"Hello, World!"}
$ curl -si localhost:9202/db/post/1
HTTP/1.1 200 OK
content-type: application/json
{"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor aliqua ut ipsum lorem dolor adipiscing elit dolore lorem magna adipiscing magna ut elit labore aliqua sed lorem consectetur ut eiusmod
$ curl -si localhost:9202/db/post/99999
HTTP/1.1 404 Not Found
$ curl -si localhost:9202/db/posts?page=2
HTTP/1.1 200 OK
content-type: application/json
[{"id":9980,"author_id":3,"title":"Ipsum Dolore Eiusmod Sit Ut Tempor","body":"amet sit amet aliqua consectetur ipsum incididunt magna et sit lorem incididunt lorem sed do adipiscing ut sed consectetur sit sit magna sit 
$ curl -si localhost:9202/db/posts
HTTP/1.1 200 OK
content-type: application/json
[{"id":10000,"author_id":16,"title":"Et Sit Dolor Consectetur Labore Sit","body":"adipiscing incididunt eiusmod eiusmod adipiscing ipsum incididunt incididunt labore eiusmod dolore magna adipiscing magna tempor eiusmod e
page2 count/first/last id: 20 9980 9961
```
