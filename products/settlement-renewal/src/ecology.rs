//! Finite conversion physics. Controllers never receive this state.
use crate::model::{Checkpoint, Config, RecordKind, State};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub const DURATION: u64 = 12;
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Mode {
    Finite,
    Renewable,
    Limited,
    Exhausted,
    NoEnergy,
    NoWater,
}
impl std::str::FromStr for Mode {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        match s {
            "Finite" => Ok(Self::Finite),
            "Renewable" => Ok(Self::Renewable),
            "Limited" => Ok(Self::Limited),
            "Exhausted" => Ok(Self::Exhausted),
            "NoEnergy" => Ok(Self::NoEnergy),
            "NoWater" => Ok(Self::NoWater),
            _ => Err("unknown environment profile".into()),
        }
    }
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pending {
    pub start: u64,
    pub due: u64,
    pub start_record: u64,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Site {
    pub biomass: u64,
    pub water: u64,
    pub energy: u64,
    pub started: u64,
    pub produced: u64,
    pub pending: Option<Pending>,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Environment {
    pub mode: Mode,
    pub sites: BTreeMap<u32, Site>,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Phase {
    Started,
    Produced,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Event {
    pub place: u32,
    pub phase: Phase,
    pub conversion: Pending,
}

impl Environment {
    pub fn new(mode: Mode, population: usize) -> Self {
        let n = population as u64;
        let pools = match mode {
            Mode::Finite => (0, 0, 0),
            Mode::Renewable => (32 * n, 32 * n, 32 * n),
            Mode::Limited => (2 * n, 2 * n, 2 * n),
            Mode::Exhausted => (0, 32 * n, 32 * n),
            Mode::NoEnergy => (32 * n, 32 * n, 0),
            Mode::NoWater => (32 * n, 0, 32 * n),
        };
        Self {
            mode,
            sites: (1..=2)
                .map(|p| {
                    (
                        p,
                        Site {
                            biomass: pools.0,
                            water: pools.1,
                            energy: pools.2,
                            started: 0,
                            produced: 0,
                            pending: None,
                        },
                    )
                })
                .collect(),
        }
    }
    pub fn produced_total(&self) -> u64 {
        self.sites.values().map(|s| s.produced).sum()
    }
    pub fn transition(
        &mut self,
        tick: u64,
        config: &Config,
        food: &mut BTreeMap<u32, u32>,
        first_record: u64,
    ) -> Vec<Event> {
        let mut events = Vec::new();
        for (place, s) in &mut self.sites {
            if s.pending.as_ref().is_some_and(|p| p.due == tick) {
                let conversion = s.pending.take().unwrap();
                *food.get_mut(place).unwrap() += 1;
                s.produced += 1;
                events.push(Event {
                    place: *place,
                    phase: Phase::Produced,
                    conversion,
                });
            }
            let capacity = config.population as u32 * if *place == 1 { 7 } else { 4 };
            if s.pending.is_none()
                && food[place] < capacity
                && s.biomass > 0
                && s.water > 0
                && s.energy > 0
                && tick + DURATION <= config.horizon
            {
                let conversion = Pending {
                    start: tick,
                    due: tick + DURATION,
                    start_record: first_record + events.len() as u64,
                };
                s.biomass -= 1;
                s.water -= 1;
                s.energy -= 1;
                s.started += 1;
                s.pending = Some(conversion.clone());
                events.push(Event {
                    place: *place,
                    phase: Phase::Started,
                    conversion,
                });
            }
        }
        events
    }
}

pub fn advance(state: &mut State) {
    let mut food = state.places.iter().map(|(id, p)| (*id, p.food)).collect();
    let events = state.environment.transition(
        state.tick,
        &state.config,
        &mut food,
        state.history.len() as u64,
    );
    for (id, amount) in food {
        state.places.get_mut(&id).unwrap().food = amount;
    }
    for event in events {
        let cause = if event.phase == Phase::Produced {
            Some(event.conversion.start_record)
        } else {
            None
        };
        state.record(None, cause, RecordKind::Renewal { event });
    }
}

pub fn validate(saved: &Checkpoint) -> Result<(), String> {
    let state = &saved.state;
    state.config.validate()?;
    if state.tick > state.config.horizon {
        return Err("invalid environmental clock".into());
    }
    // Validate the declared initial edible endowment independently of a
    // possibly corrupted terminal balance. This local RNG never changes state.
    let mut setup_random = crate::model::Random {
        state: state.config.seed,
    };
    let mut initial_food = state.config.population as u64 * 11;
    for _ in 0..state.config.population {
        initial_food += setup_random.draw(3);
        for bound in [56, 71, 71, 2] {
            setup_random.draw(bound);
        }
    }
    if state.initial_food != initial_food {
        return Err("undeclared initial edible material".into());
    }
    if state.random.state
        != setup_random
            .state
            .wrapping_add(state.tick.wrapping_mul(0x9e3779b97f4a7c15))
    {
        return Err("saved RNG does not match unchanged boundary draws".into());
    }
    let mut expected = Environment::new(state.environment.mode, state.config.population);
    let n = state.config.population as u32;
    let mut food = BTreeMap::from([(0, 0), (1, 7 * n), (2, 4 * n)]);
    let mut jobs = BTreeMap::new();
    let mut cursor = 0;
    for tick in 1..=state.tick {
        for event in expected.transition(tick, &state.config, &mut food, cursor as u64) {
            let r = state
                .history
                .get(cursor)
                .ok_or("missing ecological event")?;
            let cause = if event.phase == Phase::Produced {
                Some(event.conversion.start_record)
            } else {
                None
            };
            if r.id != cursor as u64
                || r.tick != tick
                || r.actor.is_some()
                || r.cause != cause
                || r.kind != (RecordKind::Renewal { event })
            {
                return Err("invalid ecological phase/event/input/capacity".into());
            }
            cursor += 1;
        }
        while let Some(r) = state.history.get(cursor).filter(|r| r.tick == tick) {
            match &r.kind {
                RecordKind::Renewal { .. } => return Err("unexpected ecological event".into()),
                RecordKind::Started { commitment } => {
                    jobs.insert(commitment.id, commitment);
                }
                RecordKind::Finished {
                    commitment,
                    outcome,
                    units,
                } => {
                    let j = jobs
                        .get(commitment)
                        .ok_or("material completion lacks start")?;
                    if matches!(
                        j.work,
                        crate::model::Work::Gather | crate::model::Work::JointGather
                    ) {
                        let required = j.participants.len() as u32;
                        let available = food.get_mut(&j.place).ok_or("unknown source")?;
                        let success = *available >= required;
                        if *units != if success { required } else { 0 }
                            || outcome
                                != if success {
                                    if required == 2 {
                                        "gathered_together"
                                    } else {
                                        "gathered"
                                    }
                                } else {
                                    "depleted"
                                }
                        {
                            return Err("harvest differs from physical source".into());
                        }
                        if success {
                            *available -= required;
                        }
                    }
                }
                _ => (),
            }
            cursor += 1;
        }
    }
    if cursor != state.history.len()
        || expected != state.environment
        || food
            .iter()
            .any(|(id, amount)| state.places.get(id).is_none_or(|p| p.food != *amount))
    {
        return Err("environment/source state differs from exact physical prefix".into());
    }
    Ok(())
}

impl crate::Settlement {
    pub fn new_environment(config: Config, mode: Mode) -> Result<Self, String> {
        let population = config.population;
        let world = Self::new(config)?;
        let mut saved = world.checkpoint();
        saved.state.environment = Environment::new(mode, population);
        Self::restore(saved)
    }
}
