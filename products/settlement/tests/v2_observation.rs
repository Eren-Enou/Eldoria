//! Headless checks of the actual observer modules; no eframe or window required.
#![allow(dead_code)]
extern crate self as eldoria_observer;
#[path = "../../settlement-observer/src/host.rs"]
pub mod host;
#[path = "../../settlement-observer/src/notebook.rs"]
pub mod notebook;
#[path = "../../settlement-observer/tests/notebook.rs"]
mod original_notebook_tests;
#[path = "../../settlement-observer/tests/observer.rs"]
mod original_observer_tests;
#[path = "../../settlement-observer/src/projection.rs"]
pub mod projection;

use eldoria_settlement::{Config, Settlement, storage};

#[test]
fn real_observer_queries_preserve_execution_and_export_exact_notebook_anchors() {
    let mut world = Settlement::new(Config {
        population: 8,
        seed: 42,
        horizon: 512,
    })
    .unwrap();
    world.advance(512).unwrap();
    let before = storage::encode(&world).unwrap();
    let mut index = projection::Index::default();
    index.update(&world);
    let anchors: Vec<_> = world
        .state()
        .history
        .iter()
        .map(|record| notebook::Anchor {
            world: notebook::world_key(&world),
            record: record.id,
            tick: record.tick,
            prefix: index.prefix(record.id).unwrap().to_owned(),
        })
        .collect();
    assert_eq!(storage::encode(&world).unwrap(), before);
    index.update(&world);
    assert_eq!(index.prefix(0), Some(anchors[0].prefix.as_str()));
    if let Some(path) = std::env::var_os("SETTLEMENT_V2_ANCHORS") {
        storage::write_new(
            std::path::Path::new(&path),
            &serde_json::to_vec(&anchors).unwrap(),
        )
        .unwrap();
    }
}
