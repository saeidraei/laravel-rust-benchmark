mod db;

use db::{Db, Post};
use rocket::http::Status;
use rocket::serde::json::Json;
use rocket::{get, routes, State};
use rocket::config::LogLevel;
use serde::Serialize;

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[get("/plaintext")]
fn plaintext() -> &'static str {
    "Hello, World!"
}

#[get("/json")]
fn json() -> Json<Message> {
    Json(Message { message: "Hello, World!" })
}

#[get("/db/post/<id>")]
async fn get_post(db: &State<Db>, id: i32) -> Result<Json<Post>, Status> {
    match db.post(id).await {
        Ok(Some(p)) => Ok(Json(p)),
        Ok(None) => Err(Status::NotFound),
        Err(_) => Err(Status::InternalServerError),
    }
}

#[get("/db/posts?<page>")]
async fn get_posts(db: &State<Db>, page: Option<i64>) -> Result<Json<Vec<Post>>, Status> {
    db.posts(page.unwrap_or(1))
        .await
        .map(Json)
        .map_err(|_| Status::InternalServerError)
}

#[rocket::launch]
async fn rocket() -> _ {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL");
    let port: u16 = std::env::var("PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8080);
    let db = Db::connect(&url).await;

    let config = rocket::Config {
        address: "127.0.0.1".parse().unwrap(),
        port,
        log_level: LogLevel::Off,
        cli_colors: false,
        ..rocket::Config::release_default()
    };

    rocket::custom(config)
        .manage(db)
        .mount("/", routes![plaintext, json, get_post, get_posts])
}
