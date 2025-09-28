use std::sync::Mutex;
use rand::Rng;
use crate::server::Server;
use crate::BalanceState;

pub trait BalancePolicy : Send + Sync {
    fn next_server<'a>(&self, state: &'a BalanceState) -> &'a Server;
}
pub  struct RoundRobin { 
    pub current: Mutex<usize>,
}
impl RoundRobin {
    pub fn new() -> Self {
        RoundRobin { current: Mutex::new(0) }
    }
}
impl BalancePolicy for RoundRobin {
    fn next_server<'a>(&self, state: &'a BalanceState) -> &'a Server {
        let mut current = self.current.lock().unwrap();
        let used = *current;
        *current = (*current + 1) % state.servers.len();
        return &state.servers[used]
    }
}
pub struct LeastQueue { 

}

impl LeastQueue {
    pub fn new() -> Self {
        LeastQueue {  }
    }
}
impl BalancePolicy for LeastQueue {
    fn next_server<'a>(&self, state: &'a BalanceState) -> &'a Server {
        state.servers.iter().min_by_key(|s| s.queue.len()).unwrap()
    }
}


pub struct RandomBalance {
}

impl RandomBalance {
    pub fn new() -> Self {
        RandomBalance {  }
    }
}
impl BalancePolicy for RandomBalance {
    fn next_server<'a>(&self, state: &'a BalanceState) -> &'a Server {
        let mut rng = rand::rng();
        let idx = rng.random_range(0..state.servers.len());
        &state.servers[idx]
    }
}

