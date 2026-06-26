# Mnemos

**AI-assisted crypto wallet recovery — seed phrases & passwords, recovered without ever leaving your machine.**

Built by **Zexlabs** — *"Built by red teamers. Secured before it ships."*

---

## What is Mnemos?

Mnemos helps you recover access to a crypto wallet when you've lost part of your seed phrase or forgotten your wallet password. It uses an AI-guided interview to narrow down what you remember, then runs fully offline cryptographic verification to confirm the result — your real seed words and password attempts never leave your device or get sent to any AI model.

Two recovery modes:
- **Seed phrase recovery** — for missing, misremembered, or scrambled BIP39 mnemonics
- **Password/keystore recovery** — for forgotten passwords on encrypted wallet files (wallet.dat, keystore.json, Electrum, etc.)

---

## Setup

**Requirements:**
- Python 3.10+
- Rust toolchain (`rustc`, `cargo`)
- Hashcat (CPU mode) — `apt install hashcat` on Kali/Debian-based systems
- An OpenRouter API key (for the interview/candidate-generation layer)

**Install:**
```bash
git clone https://github.com/zexlabs/mnemos.git
cd mnemos
pip install -r requirements.txt --break-system-packages
cargo build --release --manifest-path engine/Cargo.toml
export OPENROUTER_API_KEY=your_key_here
```

---

## Usage

**Seed phrase recovery:**
```bash
python recover.py --mode seed --wallet-file ./wallet.json --target-address 1A1zP1...
```

**Password/keystore recovery:**
```bash
python recover.py --mode password --wallet-file ./wallet.dat
```

The tool will:
1. Walk you through a short guided interview about what you remember
2. Show an estimated success probability and runtime before starting
3. Run the recovery loop automatically
4. Stop and report the result the moment a match is verified

No manual wordlist crafting, no manual Hashcat flag-tuning — Mnemos handles the orchestration.

---

## Architecture

```
Interview Layer (LLM) → Candidate Generation (AI + rules) → Verification Engine (offline) → Result / Retry Loop
```

- **Interview Layer**: OpenRouter (Gemini Flash 2.0 / DeepSeek R1) — receives only memory hints, never real secret material
- **Candidate Generation**: fuzzy/phonetic matching for seed words; AI-expanded wordlists + rules for passwords
- **Verification Engine**: Rust (BIP32/44 derivation + checksum validation) for seed mode; Hashcat/btcrecover subprocess for password mode — runs 100% locally, offline, zero network calls during verification
- **Orchestrator**: single Python entry point gluing the full pipeline together

Full technical detail in `MNEMOS_PRD.md`.

---

## Demo

```
$ python recover.py --mode seed --wallet-file ./test_wallet.json --target-address 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa

> Mnemos: Let's recover your seed phrase. How many words do you remember clearly?
> You: 9 out of 12
> Mnemos: Got it. Estimated success probability: 91% | Estimated runtime: ~3 min
> Mnemos: Searching...
> Mnemos: ✓ Match found. Recovered phrase saved to ./recovered_phrase.enc (local only)
```

---

## Freelance Pitch

Lost access to a crypto wallet costs real money sitting locked behind a forgotten word or password — and most of the "recovery services" advertising help are scams that demand your full seed phrase upfront. Mnemos is built the opposite way: everything sensitive stays on your own machine, you only pay if recovery succeeds, and the AI layer does the tedious part (turning vague memory into a real search) instead of you manually running cracking tools for days.

Built by **Zexlabs** — red-teamers and full-stack engineers who build security tooling that ships, not vaporware. Available for custom recovery cases, white-label licensing, or integration into existing wallet/exchange support flows.

Contact: hello@zexlabs.com.ng · zexlabs.com.ng

---

**Zexlabs** — *Built by red teamers. Secured before it ships.*
Written by zexlabs
