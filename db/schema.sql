CREATE TABLE posts (id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, views INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX posts_author_idx ON posts(author_id);
