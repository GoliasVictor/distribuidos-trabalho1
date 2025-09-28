use serde;

#[derive(serde::Deserialize)]
pub enum Method {
	RoundRobin,
	LeastQueue,
	Random
}

#[derive(serde::Deserialize)]
pub struct ServerConfig {
	pub id: i32,
	pub url: String,
	pub weight: u32
}
#[derive(serde::Deserialize)]
pub struct Config {
	pub method: Method,
	pub servers: Vec<ServerConfig>
}