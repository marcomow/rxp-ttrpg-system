//! 8. Campaign. What are we trying to reach, and how hard is it?
//!
//! Always true: there is more than one route.
mod draw;
mod targets;

pub use draw::{draw, strength, Desk, Draft, Placed, Role};
pub use targets::{Condition, Progress, Target};
