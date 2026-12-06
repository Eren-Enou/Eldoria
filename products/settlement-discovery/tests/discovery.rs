use eldoria_settlement_discovery::{
    CharacterId, Config, Settlement, discovery,
    ecology::Mode as Environment,
    model::{Action, OwnedView, PublicPerson, SiteBelief},
    policy::{Controller, Utility},
    storage,
};
use std::collections::VecDeque;

fn probe() -> OwnedView {
    let mut v = Settlement::new_policy(
        Config {
            seed: 1,
            population: 8,
            horizon: 1024,
        },
        Environment::Finite,
        discovery::Mode::Fixed,
    )
    .unwrap()
    .owned_view(CharacterId(1001))
    .unwrap();
    v.tick = 512;
    v.remaining = 512;
    v.own.place = 0;
    v.own.food = 0;
    v.own.hunger = 100;
    v.own.reserve_goal = 2;
    v.own.caution = 0;
    v.own.memories.clear();
    v.own.beliefs = VecDeque::from([
        SiteBelief {
            place: 0,
            stock: 0,
            observed_at: 512,
            receipt: 0,
        },
        SiteBelief {
            place: 1,
            stock: 0,
            observed_at: 0,
            receipt: 1,
        },
    ]);
    v.neighbors = vec![1];
    v.people.clear();
    v.incoming.clear();
    v
}

#[test]
fn exact_age_cost_scope_and_ties() {
    let mut v = probe();
    for (age, expected) in [
        (0, 0),
        (63, 0),
        (64, 8),
        (319, 56),
        (320, 72),
        (511, 104),
        (512, 120),
        (9999, 120),
    ] {
        v.tick = age;
        assert_eq!(discovery::bonus(&v, 1), expected);
    }
    v = probe();
    assert_eq!(
        discovery::decide(discovery::Mode::Investigate, &v).selected,
        Action::Travel { to: 1 }
    );
    v.own.reserve_goal = 1;
    v.tick = 320;
    assert_eq!(
        discovery::decide(discovery::Mode::Investigate, &v).selected,
        Action::Wait
    );
    v = probe();
    v.own.beliefs.pop_back();
    assert_eq!(discovery::bonus(&v, 1), 120);
    for case in 0..5 {
        let mut bad = probe();
        match case {
            0 => bad.own.food = 1,
            1 => bad.own.hunger = 59,
            2 => bad.remaining = 5,
            3 => bad.own.beliefs[0].stock = 1,
            _ => bad.own.beliefs[1].stock = 1,
        }
        assert_eq!(discovery::bonus(&bad, 1), 0);
    }
}

#[test]
fn only_existing_travel_scores_change_and_alternatives_can_win() {
    let mut v = probe();
    v.people.push(PublicPerson {
        id: CharacterId(1018),
        available: true,
        asking_food: false,
    });
    let fixed = Utility.decide(&v);
    assert_eq!(fixed, discovery::decide(discovery::Mode::Fixed, &v));
    let treatment = discovery::decide(discovery::Mode::Investigate, &v);
    assert_eq!(fixed.selected, treatment.selected);
    assert_eq!(fixed.candidates.len(), treatment.candidates.len());
    for (a, b) in fixed.candidates.iter().zip(&treatment.candidates) {
        assert_eq!(a.action, b.action);
        if !matches!(a.action, Action::Travel { .. }) {
            assert_eq!(a, b);
        }
    }
}

#[test]
fn hidden_environment_has_no_initial_view_or_policy_effect() {
    let cfg = Config {
        seed: 1,
        population: 8,
        horizon: 1024,
    };
    let a = Settlement::new_policy(
        cfg.clone(),
        Environment::Finite,
        discovery::Mode::Investigate,
    )
    .unwrap();
    let b =
        Settlement::new_policy(cfg, Environment::Renewable, discovery::Mode::Investigate).unwrap();
    for id in a.characters().keys() {
        let x = a.owned_view(*id).unwrap();
        let y = b.owned_view(*id).unwrap();
        assert_eq!(x, y);
        assert_eq!(
            discovery::decide(discovery::Mode::Investigate, &x),
            discovery::decide(discovery::Mode::Investigate, &y)
        );
    }
}

#[test]
fn fixed_parent_projection_and_cross_schema_refusal() {
    for env in [
        Environment::Finite,
        Environment::Renewable,
        Environment::Limited,
    ] {
        let config = Config {
            seed: 1,
            population: 8,
            horizon: 64,
        };
        let parent_env = match env {
            Environment::Finite => eldoria_settlement_renewal::ecology::Mode::Finite,
            Environment::Renewable => eldoria_settlement_renewal::ecology::Mode::Renewable,
            _ => eldoria_settlement_renewal::ecology::Mode::Limited,
        };
        let mut parent = eldoria_settlement_renewal::Settlement::new_environment(
            eldoria_settlement_renewal::Config {
                seed: config.seed,
                population: config.population,
                horizon: config.horizon,
            },
            parent_env,
        )
        .unwrap();
        let mut new = Settlement::new_policy(config, env, discovery::Mode::Fixed).unwrap();
        parent.advance(64).unwrap();
        new.advance(64).unwrap();
        let old_bytes = eldoria_settlement_renewal::storage::encode(&parent).unwrap();
        let bytes = storage::encode(&new).unwrap();
        assert!(storage::decode(&old_bytes).is_err());
        assert!(eldoria_settlement_renewal::storage::decode(&bytes).is_err());
        let old: serde_json::Value = serde_json::from_slice(&old_bytes).unwrap();
        let mut current: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
        current["payload"]["state"]
            .as_object_mut()
            .unwrap()
            .remove("policy");
        assert_eq!(old["payload"], current["payload"]);
    }
}

#[test]
fn full_continuation_including_late_investigation_and_real_travel() {
    for policy in [discovery::Mode::Fixed, discovery::Mode::Investigate] {
        let cfg = Config {
            seed: 1,
            population: 8,
            horizon: 1024,
        };
        let mut original =
            Settlement::new_policy(cfg.clone(), Environment::Finite, policy).unwrap();
        original.advance(1024).unwrap();
        let bytes = storage::encode(&original).unwrap();
        for split in [0, 1, 9, 511, 688, 999, 1008, 1010, 1024] {
            let mut a = Settlement::new_policy(cfg.clone(), Environment::Finite, policy).unwrap();
            a.advance(split).unwrap();
            let mut reopened = storage::decode(&storage::encode(&a).unwrap()).unwrap();
            reopened.advance(1024 - split).unwrap();
            assert_eq!(bytes, storage::encode(&reopened).unwrap());
        }
        for r in &original.state().history {
            if let eldoria_settlement_discovery::model::RecordKind::Started { commitment } = &r.kind
                && matches!(
                    commitment.work,
                    eldoria_settlement_discovery::model::Work::Travel { .. }
                )
            {
                assert_eq!(commitment.due - commitment.start, 2);
            }
        }
    }
}

#[test]
fn wrong_policy_and_unregistered_stored_scores_are_rejected() {
    let mut world = Settlement::new_policy(
        Config {
            seed: 1,
            population: 8,
            horizon: 64,
        },
        Environment::Finite,
        discovery::Mode::Investigate,
    )
    .unwrap();
    world.advance(64).unwrap();
    let original = world.checkpoint();
    let mut changed = original.clone();
    changed.state.policy = discovery::Mode::Fixed;
    assert!(Settlement::restore(changed).is_err());
    let mut changed = original.clone();
    let decision = changed
        .state
        .history
        .iter_mut()
        .find_map(|r| {
            if let eldoria_settlement_discovery::model::RecordKind::Decision { choice, .. } =
                &mut r.kind
            {
                Some(choice)
            } else {
                None
            }
        })
        .unwrap();
    decision.candidates[0]
        .terms
        .insert("unregistered".into(), 1);
    decision.candidates[0].score += 1;
    assert!(Settlement::restore(changed).is_err());
    let mut changed = original;
    changed.state.places.get_mut(&1).unwrap().food += 1;
    assert!(Settlement::restore(changed).is_err());
}

#[test]
fn arrival_sensing_waits_for_the_authoritative_two_tick_journey() {
    let mut world = Settlement::new_policy(
        Config {
            seed: 1,
            population: 8,
            horizon: 64,
        },
        Environment::Finite,
        discovery::Mode::Investigate,
    )
    .unwrap();
    world.advance(1).unwrap();
    let job = world
        .state()
        .commitments
        .values()
        .find(|j| {
            matches!(
                j.work,
                eldoria_settlement_discovery::model::Work::Travel { .. }
            )
        })
        .unwrap()
        .clone();
    let id = job.participants[0];
    let beliefs = world.characters()[&id].beliefs.clone();
    world.advance(1).unwrap();
    assert_eq!(world.characters()[&id].beliefs, beliefs);
    assert_eq!(world.characters()[&id].place, job.place);
    world.advance(1).unwrap();
    if let eldoria_settlement_discovery::model::Work::Travel { to } = job.work {
        assert_eq!(world.characters()[&id].place, to);
        assert!(
            world.characters()[&id]
                .beliefs
                .iter()
                .any(|b| b.place == to && b.observed_at == 3)
        );
    }
}
