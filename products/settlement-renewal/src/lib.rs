pub mod ecology;
include!(concat!(env!("OUT_DIR"), "/host.rs"));
pub use model::{CharacterId, Config};
pub use runtime::Settlement;
