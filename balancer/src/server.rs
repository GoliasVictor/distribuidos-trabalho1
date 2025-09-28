use std::sync::Mutex;
use reqwest::Client;

use crate::metadata::Content;
pub struct ServerQueue { 
    len : Mutex<u32>
}
impl ServerQueue {
    fn new() -> Self {
        ServerQueue { len: Mutex::new(0) }
    }
    fn add(&self) {
        let mut value = self.len.lock().unwrap();
        *value = *value + 1;
    }

    fn remove(&self) {
        let mut value = self.len.lock().unwrap();
        if *value > 0 {
            *value = *value - 1;
        }
    }
    pub fn len(&self) -> u32 {
        let value = self.len.lock().unwrap();
        *value
    }
}

pub struct Server {
    pub id : i32,
	pub url: String,
	pub queue : ServerQueue,
}
impl Server { 
    pub fn new(id: i32, url: String) -> Self {
        Server { id, queue: ServerQueue::new(), url }
    }
    pub async fn process(&self, content: Content) -> Content {
        self.queue.add();
        println!("{:?}, +: {:?}", self.id, self.queue.len());
		let client = Client::new();
		let res = client.post(&self.url).json(&content).send().await.unwrap();
		let res_content : Content = res.json().await.unwrap();
		self.queue.remove();
        println!("{:?}, -: {:?}", self.id, self.queue.len());
        res_content
    }
}
