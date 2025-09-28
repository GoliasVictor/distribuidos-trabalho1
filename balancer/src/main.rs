mod config;
mod server;
mod balance;
mod metadata;

use std::panic;
use actix_web::{web, App, HttpResponse, HttpServer, Responder};
use crate::{balance::BalancePolicy, config::Config, metadata::Content, server::Server};
use serde_yaml;
struct BalanceState {
    pub servers: Vec<Server>
}

struct AppState {
    pub balance_method: Box<dyn BalancePolicy>, 
    pub balance_state: BalanceState
}

impl AppState {
    fn from_config(config: Config) -> Self {
        let servers = config.servers.into_iter().map(|s| Server::new(s.id, s.url)).collect();
        let balance_method: Box<dyn BalancePolicy> = match config.method {
            config::Method::RoundRobin => Box::new(balance::RoundRobin::new()),
            config::Method::LeastQueue => Box::new(balance::LeastQueue::new()),
            config::Method::Random => Box::new(balance::RandomBalance::new())
        };
        AppState {
            balance_method,
            balance_state: BalanceState { servers }
        }
    }
}


async fn catch_all(state: web::Data<AppState>, req: web::Json<Content>) -> impl Responder {
    let mut content = req.into_inner();
    content.lb_request_time = Some(chrono::Utc::now());
    let server = state.balance_method.next_server(&state.balance_state);
    content.server_id = Some(server.id);
    let mut content_result = server.process(content).await;
    
    content_result.lb_response_time = Some(chrono::Utc::now());
    HttpResponse::Ok().json(content_result)
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    panic::set_hook(Box::new(|panic_info| {
        println!("Panic ocorreu: {}", panic_info);
        std::process::exit(1);
    }));
    let args: Vec<String> = std::env::args().collect();
    let config_path = args.get(1).map(|s| s.as_str()).unwrap_or("config.yaml");
    let config: Config = serde_yaml::from_reader(std::fs::File::open(config_path)?).unwrap();
    let app_state = web::Data::new(AppState::from_config(config));

    HttpServer::new(move || {
        App::new()
            .app_data(app_state.clone())
            .service(web::resource("/{tail:.*}").route(web::route().to(catch_all)))
    })
    .bind("127.0.0.1:8080")?
    .run()
    .await
}