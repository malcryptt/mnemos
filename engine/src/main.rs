use bip39::{Mnemonic, Language};
use bitcoin::bip32::{DerivationPath, Xpriv};
use bitcoin::network::Network;
use bitcoin::key::Secp256k1;
use bitcoin::Address;
use clap::Parser;
use rayon::prelude::*;
use serde::Deserialize;
use std::fs;
use std::process;
use std::str::FromStr;

#[derive(Debug, Deserialize)]
struct RecoveryTask {
    word_slots: Vec<Vec<String>>,
    target_address: String,
}

#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    #[arg(short, long)]
    config: String,
}

fn generate_combinations(slots: &[Vec<String>]) -> Vec<Vec<String>> {
    if slots.is_empty() {
        return vec![vec![]];
    }
    let mut result = Vec::new();
    let first = &slots[0];
    let rest = generate_combinations(&slots[1..]);
    
    for word in first {
        for mut comb in rest.clone() {
            comb.insert(0, word.clone());
            result.push(comb);
        }
    }
    result
}

fn check_phrase(phrase: &str, target_address: &str) -> bool {
    let mnemonic = match Mnemonic::parse_in_normalized(Language::English, phrase) {
        Ok(m) => m,
        Err(_) => return false,
    };
    
    let seed = mnemonic.to_seed("");
    let secp = Secp256k1::new();
    let network = Network::Bitcoin;
    
    let master = match Xpriv::new_master(network, &seed) {
        Ok(k) => k,
        Err(_) => return false,
    };
    
    let paths = vec![
        "m/44'/0'/0'/0/0", // Legacy
        "m/49'/0'/0'/0/0", // Nested Segwit
        "m/84'/0'/0'/0/0", // Native Segwit
    ];
    
    for path_str in paths {
        let path = match DerivationPath::from_str(path_str) {
            Ok(p) => p,
            Err(_) => continue,
        };
        
        let derived_xpriv = match master.derive_priv(&secp, &path) {
            Ok(k) => k,
            Err(_) => continue,
        };
        
        let secret_key = derived_xpriv.private_key;
        let secp_pubkey = secret_key.public_key(&secp);
        let bytes = secp_pubkey.serialize();
        
        let btc_pubkey = match bitcoin::PublicKey::from_slice(&bytes) {
            Ok(pk) => pk,
            Err(_) => continue,
        };
        let btc_comp_pubkey = match bitcoin::key::CompressedPublicKey::from_slice(&bytes) {
            Ok(cpk) => cpk,
            Err(_) => continue,
        };
        
        let addr_p2pkh = Address::p2pkh(&btc_pubkey, network);
        if addr_p2pkh.to_string() == target_address { return true; }
        
        let addr_p2wpkh = Address::p2wpkh(&btc_comp_pubkey, network);
        if addr_p2wpkh.to_string() == target_address { return true; }
        
        let addr_p2sh = Address::p2shwpkh(&btc_comp_pubkey, network);
        if addr_p2sh.to_string() == target_address { return true; }
    }
    
    false
}

fn main() {
    let args = Args::parse();
    
    let config_data = fs::read_to_string(&args.config)
        .expect("Failed to read config file");
        
    let task: RecoveryTask = serde_json::from_str(&config_data)
        .expect("Failed to parse config JSON");
    
    let combs = generate_combinations(&task.word_slots);
    let phrases: Vec<String> = combs.into_iter().map(|c| c.join(" ")).collect();
    
    let found = phrases.into_par_iter().find_any(|phrase| {
        check_phrase(phrase, &task.target_address)
    });
    
    if let Some(phrase) = found {
        println!("MATCH_FOUND: {}", phrase);
        process::exit(0);
    } else {
        println!("NO_MATCH");
        process::exit(1);
    }
}
