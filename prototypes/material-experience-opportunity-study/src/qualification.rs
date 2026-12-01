//! Outer driver only. All inherited simulation and learner functions are unmodified.
use crate::{delayed, experience, preparation};
use serde::{Deserialize, Serialize};
use std::process::Command;
include!(concat!(env!("OUT_DIR"), "/qualification_stamp.rs"));

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Row {
    pub id: String,
    pub ancestor027_source025: usize,
    pub observation_pattern: String,
    pub analytical_qualification: String,
    pub config: preparation::Config,
}

pub fn rows() -> Vec<Row> {
    let value: serde_json::Value = serde_json::from_str(include_str!(
        "../../../docs/development/material-experience-next-study/proposed-candidates.json"
    ))
    .unwrap();
    let rows: Vec<Row> = serde_json::from_value(value["rows"].clone()).unwrap();
    assert_eq!(rows.len(), 432);
    rows
}

pub fn approved(id: &str) -> Row {
    let row = rows()
        .into_iter()
        .find(|r| r.id == id)
        .expect("unknown candidate");
    assert_eq!(
        row.analytical_qualification, "requires_native_fixed_qualification",
        "analytically excluded"
    );
    row.config
        .validate()
        .expect("invalid published configuration");
    assert_eq!(row.config.world.horizon, 96);
    assert!(row.config.preparation.raw_initial >= 4);
    assert!(row.config.preparation.preparation_ticks < 24);
    row
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub schema: String,
    pub source: String,
    pub catalog_sha256: String,
    pub candidate: Row,
    pub mode: String,
    pub body: preparation::Trial,
    pub learning: experience::Learning,
}

pub fn trial(id: &str) -> Trial {
    let row = approved(id);
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    assert!(
        Command::new("python")
            .args([
                "-B",
                "tools/research-design/qualification_custody.py",
                "check-published",
                SOURCE_ID
            ])
            .current_dir(root)
            .status()
            .unwrap()
            .success(),
        "published Fixed-only runtime activation required"
    );
    let (body, learning) = crate::simulation::Simulation::experience_trial27(
        row.config.clone(),
        delayed::Mode::ProjectedNeed,
        experience::Mode::Fixed,
    );
    assert_eq!(learning.mode, experience::Mode::Fixed);
    assert!(learning.receipts.is_empty() && learning.cells.iter().all(Vec::is_empty));
    Trial {
        schema: "material-experience-qualification/v1".into(),
        source: SOURCE_ID.into(),
        catalog_sha256: CATALOG_SHA256.into(),
        candidate: row,
        mode: "Fixed".into(),
        body,
        learning,
    }
}

#[cfg(test)]
mod qualification_tests {
    use super::*;
    #[test]
    fn exact_fixed_candidate_space() {
        let all = rows();
        assert_eq!(
            all.iter()
                .filter(|r| r.analytical_qualification == "requires_native_fixed_qualification")
                .count(),
            144
        );
        for row in all
            .into_iter()
            .filter(|r| r.analytical_qualification == "requires_native_fixed_qualification")
        {
            assert_eq!(approved(&row.id).config, row.config);
        }
    }
    #[test]
    #[should_panic(expected = "analytically excluded")]
    fn no_excluded_world() {
        approved("C000");
    }
    #[test]
    #[should_panic(expected = "unknown candidate")]
    fn no_unregistered_world() {
        approved("C999");
    }
}
