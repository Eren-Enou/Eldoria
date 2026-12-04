use super::*;

#[test]
fn hidden_environment_changes_cannot_change_any_local_view_field() {
    let mut world = Settlement::new_environment(
        Config { population: 8, seed: 42, horizon: 64 },
        crate::ecology::Mode::Renewable,
    ).unwrap();
    world.advance(10).unwrap();
    let saved=world.checkpoint();
    let actors: BTreeMap<_,_>=saved.characters.into_iter().map(|a|(a.id,a)).collect();
    let first=saved.state;
    let mut twin=first.clone();
    twin.environment=crate::ecology::Environment::new(crate::ecology::Mode::NoEnergy,8);
    for id in actors.keys() {
        let a=view(&first,&actors,*id,&[]);
        let b=view(&twin,&actors,*id,&[]);
        assert_eq!(a,b);
        assert_eq!(Utility.decide(&a),Utility.decide(&b));
    }
}
