use laravel::model::model;

#[model(table = "posts")]
pub struct Post {
    pub id: i32,
    pub author_id: i32,
    pub title: String,
    pub body: String,
    pub views: i32,
    #[column("created_at")]
    #[serde(rename = "created_at")]
    pub posted_at: String,
}
