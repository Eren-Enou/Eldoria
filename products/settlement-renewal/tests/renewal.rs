use eldoria_settlement_renewal::{
    Config, Settlement,
    ecology::{Environment, Mode, Phase},
    model::CharacterId,
    policy, storage,
};
use std::collections::BTreeMap;

fn config(horizon: u64) -> Config {
    Config {
        population: 8,
        seed: 42,
        horizon,
    }
}

#[test]
fn finite_inputs_capacity_delay_and_horizon_are_physical() {
    let cfg = config(64);
    let mut env = Environment::new(Mode::Renewable, 8);
    let mut food = BTreeMap::from([(0, 0), (1, 56), (2, 32)]);
    assert!(env.transition(1, &cfg, &mut food, 0).is_empty());
    food.insert(1, 0);
    let events = env.transition(2, &cfg, &mut food, 10);
    assert_eq!(events.len(), 1);
    assert_eq!(events[0].phase, Phase::Started);
    assert_eq!(events[0].conversion.due, 14);
    assert_eq!(env.sites[&1].biomass, 255);
    for tick in 3..14 {
        assert!(env.transition(tick, &cfg, &mut food, 11).is_empty());
    }
    let events = env.transition(14, &cfg, &mut food, 11);
    assert_eq!(events.len(), 2);
    assert_eq!(events[0].phase, Phase::Produced);
    assert_eq!(food[&1], 1);
    assert_eq!(env.sites[&1].started, 2);
    assert_eq!(env.sites[&1].produced, 1);
    assert_eq!(env.sites[&1].water, 254);
    assert_eq!(env.sites[&1].energy, 254);
    for mode in [Mode::Finite, Mode::Exhausted, Mode::NoEnergy, Mode::NoWater] {
        let mut blocked = Environment::new(mode, 8);
        let before = blocked.clone();
        assert!(
            blocked
                .transition(1, &cfg, &mut BTreeMap::from([(0, 0), (1, 0), (2, 0)]), 0)
                .is_empty()
        );
        assert_eq!(blocked, before);
    }
    let mut end = Environment::new(Mode::Renewable, 8);
    assert!(
        end.transition(53, &cfg, &mut BTreeMap::from([(0, 0), (1, 0), (2, 0)]), 0)
            .is_empty()
    );
}

#[test]
fn all_safe_prefixes_resume_exactly_with_inflight_ecology() {
    let mut full = Settlement::new_environment(config(64), Mode::Renewable).unwrap();
    full.advance(64).unwrap();
    assert!(full.state().environment.produced_total() > 0);
    let expected = storage::encode(&full).unwrap();
    let mut pending_seen = false;
    for split in 0..=64 {
        let mut w = Settlement::new_environment(config(64), Mode::Renewable).unwrap();
        w.advance(split).unwrap();
        pending_seen |= w
            .state()
            .environment
            .sites
            .values()
            .any(|s| s.pending.is_some());
        let mut reopened = storage::decode(&storage::encode(&w).unwrap()).unwrap();
        reopened.advance(64 - split).unwrap();
        assert_eq!(storage::encode(&reopened).unwrap(), expected);
    }
    assert!(pending_seen);
}

#[test]
fn finite_control_is_exact_and_formats_never_cross_load() {
    let mut old = eldoria_settlement::Settlement::new(eldoria_settlement::Config {
        population: 8,
        seed: 42,
        horizon: 64,
    })
    .unwrap();
    old.advance(64).unwrap();
    let mut new = Settlement::new_environment(config(64), Mode::Finite).unwrap();
    new.advance(64).unwrap();
    assert_eq!(
        serde_json::to_vec(&old.state().history).unwrap(),
        serde_json::to_vec(&new.state().history).unwrap()
    );
    let mut projected = serde_json::to_value(new.checkpoint()).unwrap();
    projected["state"]
        .as_object_mut()
        .unwrap()
        .remove("environment");
    assert_eq!(projected, serde_json::to_value(old.checkpoint()).unwrap());
    assert!(storage::decode(&eldoria_settlement::storage::encode(&old).unwrap()).is_err());
    assert!(eldoria_settlement::storage::decode(&storage::encode(&new).unwrap()).is_err());
}

#[test]
fn hidden_ecology_never_enters_controller_inputs() {
    let mut a = Settlement::new_environment(config(64), Mode::Renewable).unwrap();
    let mut b = Settlement::new_environment(config(64), Mode::Exhausted).unwrap();
    for id in a.characters().keys() {
        assert_eq!(a.owned_view(*id).unwrap(), b.owned_view(*id).unwrap());
    }
    a.advance(10).unwrap();
    b.advance(10).unwrap();
    for id in a.characters().keys() {
        let av = a.owned_view(*id).unwrap();
        let bv = b.owned_view(*id).unwrap();
        // Extra global records shift opaque receipt numbers across histories;
        // the controller ignores those numbers. Fixed-state full-view privacy
        // is separately tested inside runtime with identical recorded history.
        assert_eq!(policy::choose(&av), policy::choose(&bv));
    }
    assert_eq!(
        a.owned_view(CharacterId(99999)).unwrap_err(),
        "unknown character"
    );
}

#[test]
fn altered_pools_production_sources_and_pending_are_rejected() {
    let mut world = Settlement::new_environment(config(64), Mode::Renewable).unwrap();
    world.advance(10).unwrap();
    for fault in 0..7 {
        let mut saved = world.checkpoint();
        match fault {
            0 => saved.state.environment.sites.get_mut(&1).unwrap().biomass += 1,
            1 => saved.state.environment.sites.get_mut(&1).unwrap().produced += 1,
            2 => saved.state.places.get_mut(&1).unwrap().food += 1,
            3 => {
                saved
                    .state
                    .environment
                    .sites
                    .get_mut(&1)
                    .unwrap()
                    .pending
                    .as_mut()
                    .unwrap()
                    .due += 1
            }
            4 => saved.state.environment.mode = Mode::NoWater,
            5 => {
                saved.state.initial_food += 1;
                saved.characters[0].food += 1;
            }
            _ => saved.state.random.state ^= 1,
        }
        assert!(Settlement::restore(saved).is_err());
    }
}
