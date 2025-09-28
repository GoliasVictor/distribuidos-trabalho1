use serde;
use chrono::{DateTime, Utc};

#[derive(serde::Deserialize, serde::Serialize)]
pub struct Content {
	pub message: String,
	pub request_id: String,
	pub request_type: Option<String>,
	pub server_id: Option<i32>,
	pub lb_request_time: Option<DateTime<Utc>>,
	pub lb_response_time: Option<DateTime<Utc>>,
	pub server_request_time: Option<DateTime<Utc>>,
	pub server_response_time: Option<DateTime<Utc>>,
}

