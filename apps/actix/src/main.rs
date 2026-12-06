mod db;

use actix_web::{get, web, App, HttpResponse, HttpServer, Responder};
use db::Db;
use serde::{Deserialize, Serialize};

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[derive(Deserialize)]
struct PageQuery {
    page: Option<i64>,
}

#[get("/plaintext")]
async fn plaintext() -> impl Responder {
    HttpResponse::Ok().content_type("text/plain").body("Hello, World!")
}

#[get("/json")]
async fn json() -> impl Responder {
    web::Json(Message { message: "Hello, World!" })
}

#[get("/db/post/{id}")]
async fn get_post(db: web::Data<Db>, id: web::Path<i32>) -> impl Responder {
    match db.post(id.into_inner()).await {
        Ok(Some(p)) => HttpResponse::Ok().json(p),
        Ok(None) => HttpResponse::NotFound().finish(),
        Err(_) => HttpResponse::InternalServerError().finish(),
    }
}

#[get("/db/posts")]
async fn get_posts(db: web::Data<Db>, q: web::Query<PageQuery>) -> impl Responder {
    match db.posts(q.page.unwrap_or(1)).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().finish(),
    }
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL");
    let port: u16 = std::env::var("PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8080);
    let db = web::Data::new(Db::connect(&url).await);

    HttpServer::new(move || {
        App::new()
            .app_data(db.clone())
            .service(plaintext)
            .service(json)
            .service(get_post)
            .service(get_posts)
    })
    .bind(("127.0.0.1", port))?
    .run()
    .await
}
