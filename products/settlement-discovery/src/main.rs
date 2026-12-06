use eldoria_settlement_discovery::{
    Config, Settlement, ecology::Mode, model::RUNTIME, observer, storage,
};
use std::{
    io::{Read, Write},
    path::Path,
};

fn json(value: &impl serde::Serialize) -> Result<(), String> {
    let stdout = std::io::stdout();
    let mut out = stdout.lock();
    serde_json::to_writer(&mut out, value).map_err(|e| e.to_string())?;
    writeln!(out).map_err(|e| e.to_string())
}
fn execute() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let command = args.first().map(String::as_str).unwrap_or("help");
    if command == "identity" {
        return json(&RUNTIME);
    }
    if command == "help" || command == "--help" {
        println!(
            "settlement-discovery init NEW.json --policy Fixed|Investigate --environment PROFILE [--seed N --population N --horizon N]\nrun/resume INPUT.json --ticks N --out NEW.json\ninspect INPUT.json [--actor ID]\nevents INPUT.json [--from N --limit N]\nreplay INPUT.json\nlegacy-replay ORIGINAL_V1.json\nAll writes require fresh files; no implicit v1 migration."
        );
        return Ok(());
    }
    let input = args.get(1).ok_or("input/output path required")?;
    if command == "legacy-replay" {
        if args.len() != 2 {
            return Err("legacy-replay takes only an original v1 checkpoint".into());
        }
        let bytes = if input == "-" {
            let mut bytes = Vec::new();
            std::io::stdin()
                .take(eldoria_settlement::storage::MAX_BYTES + 1)
                .read_to_end(&mut bytes)
                .map_err(|e| e.to_string())?;
            bytes
        } else {
            std::fs::read(input).map_err(|e| e.to_string())?
        };
        let saved = eldoria_settlement::storage::decode(&bytes)?;
        let mut fresh = eldoria_settlement::Settlement::with_ids(
            saved.state().config.clone(),
            saved.characters().keys().copied().collect(),
        )?;
        fresh.advance(saved.tick())?;
        if eldoria_settlement::storage::encode(&fresh)? != bytes {
            return Err("original v1 replay differs".into());
        }
        return json(
            &serde_json::json!({"legacy_exact":true,"runtime":eldoria_settlement::model::RUNTIME}),
        );
    }
    let allowed: &[&str] = match command {
        "init" => &[
            "--policy",
            "--environment",
            "--seed",
            "--population",
            "--horizon",
        ],
        "run" | "resume" => &["--ticks", "--out"],
        "inspect" => &["--actor"],
        "events" => &["--from", "--limit"],
        "replay" => &[],
        _ => return Err("unknown command".into()),
    };
    let mut options = std::collections::BTreeMap::new();
    let (pairs, remainder) = args[2..].as_chunks::<2>();
    if !remainder.is_empty() {
        return Err("missing option value".into());
    }
    for pair in pairs {
        if !allowed.contains(&pair[0].as_str())
            || options.insert(pair[0].as_str(), pair[1].as_str()).is_some()
        {
            return Err("unknown or duplicate option".into());
        }
    }
    let number = |key, default| -> Result<u64, String> {
        options.get(key).map_or(Ok(default), |s| {
            s.parse().map_err(|_| "invalid integer".into())
        })
    };
    if command == "init" {
        let mode: Mode = options
            .get("--environment")
            .ok_or("explicit --environment required")?
            .parse()?;
        let world = Settlement::new_policy(
            Config {
                seed: number("--seed", 42)?,
                population: usize::try_from(number("--population", 8)?)
                    .map_err(|e| e.to_string())?,
                horizon: number("--horizon", 2048)?,
            },
            mode,
            options
                .get("--policy")
                .ok_or("explicit --policy required")?
                .parse()?,
        )?;
        storage::save(&world, Path::new(input))?;
        return json(&observer::snapshot(&world));
    }
    let mut world = storage::load(Path::new(input))?;
    match command {
        "run" | "resume" => {
            let ticks = options
                .get("--ticks")
                .ok_or("--ticks required")?
                .parse()
                .map_err(|_| "invalid ticks")?;
            world.advance(ticks)?;
            storage::save(
                &world,
                Path::new(options.get("--out").ok_or("--out required")?),
            )?;
            json(&observer::snapshot(&world))
        }
        "inspect" => {
            if let Some(id) = options.get("--actor") {
                json(&world.owned_view(eldoria_settlement_discovery::CharacterId(
                    id.parse().map_err(|_| "invalid actor")?,
                ))?)
            } else {
                json(&observer::snapshot(&world))
            }
        }
        "events" => json(&observer::records(
            &world,
            number("--from", 0)? as usize,
            number("--limit", 30)? as usize,
        )),
        "replay" => {
            let bytes = std::fs::read(input).map_err(|e| e.to_string())?;
            let mut fresh = Settlement::new_policy(
                world.state().config.clone(),
                world.state().environment.mode,
                world.state().policy,
            )?;
            fresh.advance(world.tick())?;
            if storage::encode(&fresh)? != bytes {
                return Err("exact native replay differs".into());
            }
            json(
                &serde_json::json!({"exact_replay":true,"runtime":RUNTIME,"records":world.state().history.len()}),
            )
        }
        _ => unreachable!(),
    }
}
fn main() {
    if let Err(e) = execute() {
        eprintln!("{e}");
        std::process::exit(1);
    }
}
