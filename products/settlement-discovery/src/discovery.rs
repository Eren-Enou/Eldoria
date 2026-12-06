//! Registered bounded willingness to investigate; no world/observer access.
use crate::{
    model::{Action, Choice, Config, OwnedView},
    policy::{Controller, Utility},
};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Mode {
    Fixed,
    Investigate,
}
impl std::str::FromStr for Mode {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        match s {
            "Fixed" => Ok(Self::Fixed),
            "Investigate" => Ok(Self::Investigate),
            _ => Err("unknown discovery policy".into()),
        }
    }
}
pub fn identity(mode: Mode) -> &'static str {
    match mode {
        Mode::Fixed => "utility/v1",
        Mode::Investigate => "investigative-travel/v1",
    }
}
pub fn bonus(view: &OwnedView, to: u32) -> i32 {
    let own = &view.own;
    if !view.incoming.is_empty()
        || own.food != 0
        || own.hunger < 60
        || view.remaining < 6
        || own
            .beliefs
            .iter()
            .any(|b| b.place == own.place && b.stock > 0)
    {
        return 0;
    }
    let buckets = match own.beliefs.iter().find(|b| b.place == to) {
        None => 8,
        Some(b) if b.stock == 0 => (view.tick.saturating_sub(b.observed_at) / 64).min(8),
        Some(_) => 0,
    };
    (16 * buckets as i32 - 4 * 2).max(0)
}
pub fn decide(mode: Mode, view: &OwnedView) -> Choice {
    let mut result = Utility.decide(view);
    if mode == Mode::Fixed || !view.incoming.is_empty() {
        return result;
    }
    for candidate in &mut result.candidates {
        if let Action::Travel { to } = candidate.action {
            let extra = bonus(view, to);
            if extra > 0 {
                candidate.terms.insert("investigation".into(), extra);
                candidate.score += extra;
            }
        }
    }
    // Original candidates already have canonical Action/ID order; retain first tie.
    result.selected = result
        .candidates
        .iter()
        .fold(&result.candidates[0], |best, next| {
            if next.score > best.score { next } else { best }
        })
        .action
        .clone();
    result
}

impl crate::Settlement {
    pub fn new_policy(
        config: Config,
        environment: crate::ecology::Mode,
        policy: Mode,
    ) -> Result<Self, String> {
        let world = Self::new_environment(config, environment)?;
        let mut saved = world.checkpoint();
        saved.state.policy = policy;
        Self::restore(saved)
    }
}
