use std::io::{self, Read};
use woi_material_experience_opportunity_study::{
    continuation_c1, delayed, experience, qualification,
};

fn input<T: serde::de::DeserializeOwned>() -> T {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    serde_json::from_str(&text).expect("strict registered input required")
}
fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("identity") if args.len() == 2 => println!("{}", qualification::SOURCE_ID),
        Some("qualify") if args.len() == 3 => {
            serde_json::to_writer(io::stdout().lock(), &qualification::trial(&args[2])).unwrap();
            println!();
        }
        Some("legacy027") if args.len() == 2 => {
            let config: experience::Config = input();
            serde_json::to_writer(io::stdout().lock(), &experience::trial(config)).unwrap();
            println!();
        }
        Some("legacy-c1") if args.len() == 2 => {
            let config: delayed::Config = input();
            assert_eq!(
                config,
                delayed::matrix()[2 * config.source025
                    + usize::from(config.mode == delayed::Mode::ProjectedNeed)]
            );
            serde_json::to_writer(io::stdout().lock(), &continuation_c1::trial(config)).unwrap();
            println!();
        }
        _ => panic!("identity | qualify APPROVED-ID (Fixed only) | legacy027 | legacy-c1"),
    }
}
