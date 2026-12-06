use laravel::prelude::*;
use serde::Serialize;

use crate::models::Post;

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[laravel::query]
struct PageQuery {
    page: Option<i64>,
}

pub fn routes(route: &mut Router) {
    route.get("/plaintext", async || "Hello, World!");
    route.get("/json", async || Json(Message { message: "Hello, World!" }));
    route.get("/db/post/{id}", async |Params(id): Params<i32>| -> laravel::Result<Json<Post>> {
        Ok(Json(Post::find_or_fail(id).await?))
    });
    route.get("/db/posts", posts);
}

async fn posts(Query(q): Query<PageQuery>) -> laravel::Result<Json<Vec<Post>>> {
    let page = q.page.unwrap_or(1).max(1);
    let rows = Post::query()
        .order_by(Post::id.desc())
        .limit(20)
        .offset(((page - 1) * 20) as u64)
        .get()
        .await?;
    Ok(Json(rows))
}
