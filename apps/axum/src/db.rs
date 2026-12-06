use serde::Serialize;
use sqlx::postgres::PgPoolOptions;
use sqlx::sqlite::{SqliteConnectOptions, SqlitePoolOptions};
use sqlx::{FromRow, PgPool, SqlitePool};
use std::str::FromStr;

#[derive(Serialize, FromRow)]
pub struct Post {
    pub id: i32,
    pub author_id: i32,
    pub title: String,
    pub body: String,
    pub views: i32,
    pub created_at: String,
}

#[derive(Clone)]
pub enum Db {
    Pg(PgPool),
    Sqlite(SqlitePool),
}


// Benchmark variant switch: TEST_BEFORE_ACQUIRE=0 disables sqlx's per-acquire ping (as Laravel Rust does).
fn tba() -> bool {
    std::env::var("TEST_BEFORE_ACQUIRE").map(|v| v != "0").unwrap_or(true)
}

impl Db {
    pub async fn connect(url: &str) -> Db {
        if url.starts_with("postgres") {
            Db::Pg(
                PgPoolOptions::new()
                    .max_connections(16)
                    .min_connections(16)
                    .test_before_acquire(tba())
                    .connect(url)
                    .await
                    .expect("pg connect"),
            )
        } else {
            let opts = SqliteConnectOptions::from_str(url).expect("sqlite url").read_only(true);
            Db::Sqlite(
                SqlitePoolOptions::new()
                    .max_connections(16)
                    .min_connections(16)
                    .test_before_acquire(tba())
                    .connect_with(opts)
                    .await
                    .expect("sqlite connect"),
            )
        }
    }

    pub async fn post(&self, id: i32) -> Result<Option<Post>, sqlx::Error> {
        match self {
            Db::Pg(p) => {
                sqlx::query_as::<_, Post>("SELECT id, author_id, title, body, views, created_at FROM posts WHERE id = $1").bind(id).fetch_optional(p).await
            }
            Db::Sqlite(p) => {
                sqlx::query_as::<_, Post>("SELECT id, author_id, title, body, views, created_at FROM posts WHERE id = ?").bind(id).fetch_optional(p).await
            }
        }
    }

    pub async fn posts(&self, page: i64) -> Result<Vec<Post>, sqlx::Error> {
        let offset = (page.max(1) - 1) * 20;
        match self {
            Db::Pg(p) => sqlx::query_as::<_, Post>("SELECT id, author_id, title, body, views, created_at FROM posts ORDER BY id DESC LIMIT 20 OFFSET $1").bind(offset).fetch_all(p).await,
            Db::Sqlite(p) => sqlx::query_as::<_, Post>("SELECT id, author_id, title, body, views, created_at FROM posts ORDER BY id DESC LIMIT 20 OFFSET ?").bind(offset).fetch_all(p).await,
        }
    }
}
