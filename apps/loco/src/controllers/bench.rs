use axum::extract::{Path, Query, State};
use loco_rs::prelude::*;
use sea_orm::{EntityTrait, QueryOrder, QuerySelect};
use serde::{Deserialize, Serialize};

use crate::models::posts;

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[derive(Deserialize)]
struct PageQuery {
    page: Option<u64>,
}

async fn plaintext() -> Result<Response> {
    format::text("Hello, World!")
}

async fn json() -> Result<Response> {
    format::json(Message { message: "Hello, World!" })
}

async fn post(State(ctx): State<AppContext>, Path(id): Path<i32>) -> Result<Response> {
    match posts::Entity::find_by_id(id).one(&ctx.db).await? {
        Some(p) => format::json(p),
        None => not_found(),
    }
}

async fn posts_page(State(ctx): State<AppContext>, Query(q): Query<PageQuery>) -> Result<Response> {
    let page = q.page.unwrap_or(1).max(1);
    let rows = posts::Entity::find()
        .order_by_desc(posts::Column::Id)
        .limit(20)
        .offset((page - 1) * 20)
        .all(&ctx.db)
        .await?;
    format::json(rows)
}

pub fn routes() -> Routes {
    Routes::new()
        .add("/plaintext", get(plaintext))
        .add("/json", get(json))
        .add("/db/post/{id}", get(post))
        .add("/db/posts", get(posts_page))
}
