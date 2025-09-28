 
use std::{panic, sync::Mutex};
use actix_web::{cookie::time::Date, web, App, HttpRequest, HttpResponse, HttpServer, Responder};
use serde_yaml;
use serde;
use chrono::{Utc, DateTime};
use tokio::time::{sleep, Duration};
 
struct AppState {
    pub l: Mutex<i32>, 
}
#[derive(serde::Deserialize, serde::Serialize)]
pub struct Content {
	pub message: String,
	pub request_id: String,
	pub server_id: Option<i32>,
	pub lb_request_time: Option<DateTime<Utc>>,
	pub lb_response_time: Option<DateTime<Utc>>,
	pub server_request_time: Option<DateTime<Utc>>,
	pub server_response_time: Option<DateTime<Utc>>,
}

async fn catch_all(state: web::Data<AppState>, mut req: web::Json<Content>) -> impl Responder {
    let l : i32 = *state.l.lock().unwrap();
    req.server_request_time = Some(Utc::now());
    sleep(Duration::from_millis(100*(l as u64))).await;
    req.server_response_time = Some(Utc::now());
    HttpResponse::Ok().json(req)
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    panic::set_hook(Box::new(|panic_info| {
        println!("Panic ocorreu: {}", panic_info);
        std::process::exit(1);
    }));
    let args: Vec<String> = std::env::args().collect();
    let port : u16 = args.get(1).map(|s| s.to_string()).unwrap().parse().unwrap();
    let l : i32 = args.get(2).map(|s| s.to_string()).unwrap().parse().unwrap();

    let app_state = web::Data::new(AppState {
        l : Mutex::new(l)
    });

    HttpServer::new(move || {
        App::new()
            .app_data(app_state.clone())
            .service(web::resource("/{tail:.*}").route(web::route().to(catch_all)))
    })
    .bind(("0.0.0.0", port))?
    .run()
    .await
}