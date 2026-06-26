# Mnemos — Product Requirements Document

**Built by Zexlabs** — *"Built by red teamers. Secured before it ships."*

---

## 1. Product Summary

**Mnemos** is an AI-assisted crypto wallet recovery tool that helps users reconstruct lost or partial BIP39 seed phrases and recover forgotten wallet passwords, without ever transmitting real secret material off the user's device. It combines an LLM-driven intake/narrowing layer with deterministic, offline cryptographic verification — positioning it as a trustworthy alternative to the largely scam-saturated "crypto recovery service" market.

**Tagline**: *"What you forgot, reconstructed."*

---

## 2. Problem Statement

Crypto users routinely lose partial access to wallets through:
- Misremembered, incomplete, or scrambled BIP39 seed phrases
- Forgotten passwords on encrypted wallet files (keystore.json, wallet.dat, Electrum)

Existing solutions fall into two bad categories:
1. **Scam recovery services** — fake testimonials, demand upfront payment or full seed/private key submission, no real technical capability
2. **Legitimate but manual tools** (btcrecover, Hashcat) — powerful but require significant technical skill, manual wordlist crafting, and CLI fluency most victims don't have

**Gap**: no product combines AI-assisted, low-effort intake with verifiably trustworthy, fully local execution.

---

## 3. Goals / Non-Goals

**Goals:**
- Recover access via partial seed phrase or forgotten password, with AI narrowing the search space
- Keep all real secret material local — zero transmission of seed words/passwords to any server or LLM call
- Make the experience low-effort: a guided interview replaces manual wordlist/rule crafting
- Build trust as a differentiator in a scam-heavy market (proof-of-ownership gating, no-recovery-no-fee, transparent success-rate estimates)

**Non-Goals (v1):**
- Stolen-fund tracing/recovery (scam victim fund tracing across exchanges) — different legal/technical domain, not in scope
- Hardware wallet PIN/chip-level recovery — requires physical hardware work, out of scope
- Exchange account recovery (2FA lockouts, KYC disputes) — a support-ticket problem, not a cryptographic one
- Custody of recovered funds — Mnemos never holds or transfers user funds

---

## 4. Target Users

- Individual crypto holders who've lost partial access to a personal wallet (primary)
- Small estates/families recovering a deceased relative's wallet with partial info (secondary)
- Other security professionals/agencies needing a white-label recovery toolkit (B2B tier, future)

---

## 5. Features

### 5.1 Core Recovery Features

| Feature | Description | Mode |
|---|---|---|
| Guided memory interview | Conversational intake extracting structured clues (word fragments, position guesses, password patterns) | Both |
| Fuzzy seed-word matching | Matches misremembered/misspelled words against BIP39 wordlist via edit-distance + phonetic similarity | Seed |
| Checksum-first filtering | Validates BIP39 checksum before any expensive derivation work — eliminates ~99%+ of invalid candidates instantly | Seed |
| Address-match verification | Confirms candidate phrase against a user-supplied target address (proof-of-ownership gate) | Seed |
| AI-generated wordlist + rules | Expands password hints into Hashcat-compatible mutated wordlists (leetspeak, casing, year ranges, separators) | Password |
| KDF detection & warning | Identifies wallet's key-derivation function (AES vs. scrypt vs. Argon2id) and warns upfront if cracking is computationally intractable on available hardware | Password |
| Success probability estimator | Before running, estimates % likelihood of success + expected runtime based on search-space size and hint quality | Both |
| Second-round retry loop | On exhaustion with no hit, automatically requests an expanded/adjusted candidate set from the LLM based on what failed | Both |
| Local-only verification | All cryptographic proof steps run offline; no real secret data is ever sent to a server or LLM | Both |

### 5.2 Trust & Business Features

| Feature | Description |
|---|---|
| Proof-of-ownership gate | Requires a claimed target address/wallet identifier before deep brute-force begins |
| No-recovery-no-fee billing | Contingency-based pricing tied to actual successful recovery |
| Refundable diagnostic fee | Small upfront fee for initial assessment, refunded if case is declined as infeasible |
| Audit log + signed engagement | Every job logged locally; formal engagement agreement signed before work begins |
| Tiered pricing | 10–15% (easy seed cases) up to 30–35% (hard password cases) of recovered value, scaled by difficulty |
| Self-serve vs. white-glove tiers | Flat-fee automated tool tier for low-value wallets; contingency-based human-reviewed tier for complex/high-value cases |

### 5.3 Out-of-Scope / Future Considerations
- Multi-language BIP39 wordlist support (non-English mnemonics)
- Cloud-assisted GPU tier for heavy password cracking (RunPod/Vast.ai on-demand)
- B2B white-label licensing for other security firms
- Mobile companion app for guided intake (interview layer only — verification stays desktop-bound for security)

---

## 6. Architecture

### 6.1 Pipeline

```
Interview Layer (LLM) → Candidate Generation (AI + rules) → Verification Engine (deterministic, offline) → Result / Retry Loop
```

### 6.2 Components

- **Interview Layer**: OpenRouter (Gemini Flash 2.0 / DeepSeek R1) — structured JSON output only, never receives full real secrets, only fragments/hints
- **Candidate Generation**:
  - Seed mode: fuzzy/phonetic matching + permutation generation, constrained by checksum validity
  - Password mode: AI-expanded wordlist + Hashcat rules file generation
- **Verification Engine** (zero AI, fully offline):
  - Seed mode: Rust (`bip39`, `bitcoin` crates) — BIP32/44 derivation + checksum validation + address matching
  - Password mode: subprocess wrapper around Hashcat (CPU) / btcrecover
- **Orchestrator** (`recover.py`): single entry point gluing interview → candidate gen → verification → result handling, with built-in retry loop and probability/runtime estimation
- **Frontend**: Next.js web UI for the business-facing product; CLI mode for power users

### 6.3 Security Boundary (critical)

```
┌─────────────── LOCAL / OFFLINE ───────────────┐      ┌────── REMOTE ──────┐
│  Verification Engine (Rust/Hashcat)           │      │  LLM (OpenRouter)   │
│  Real seed fragments / password attempts      │  X───│  Hints/metadata     │
│  NEVER cross this boundary                    │      │  ONLY               │
└────────────────────────────────────────────────┘      └─────────────────────┘
```

This boundary is enforced at the orchestrator level — the LLM prompt-construction function strictly whitelists which fields are forwarded (hints, counts, patterns) and blacklists raw secret fields.

---

## 7. Logic Detail

### 7.1 Seed Recovery Logic

1. Parse known words + positions, unknown positions, word count, hints
2. For each unknown position, generate ranked candidate word list (fuzzy match + hint constraints)
3. Generate permutations across unknown positions (bounded by hint-based pruning)
4. Filter: BIP39 checksum validity (cheap, O(1) per candidate)
5. For checksum-valid candidates: derive BIP32/44 address(es)
6. Compare against user-supplied target address
7. On match: halt, return phrase
8. On exhaustion: report failure + search space coverage, offer second-round AI-expanded hint set

### 7.2 Password Recovery Logic

1. Parse password hints (length, characters, patterns, associated dates/names)
2. LLM generates base wordlist + Hashcat rule set (mutations: leetspeak, casing, separators, year ranges)
3. Detect wallet KDF type; estimate guesses/sec achievable on local CPU
4. Run Hashcat/btcrecover against generated wordlist+rules
5. On success: decrypt and return recovered password/keys
6. On failure: report coverage, offer expanded second-round wordlist, or flag case as intractable on current hardware (recommend cloud-assisted tier)

---

## 8. Tech Stack

| Layer | Tech |
|---|---|
| AI / LLM | OpenRouter API — Gemini Flash 2.0, DeepSeek R1 |
| Seed verification engine | Rust (`bip39`, `bitcoin` crates) |
| Password cracking backend | Hashcat (CPU mode), btcrecover |
| Orchestrator | Python 3 |
| Frontend | Next.js |
| Heavy-compute tier (future) | On-demand cloud GPU (RunPod / Vast.ai) |

---

## 9. Success Metrics

- **Recovery success rate** by case type (tracked separately for seed vs. password, by difficulty tier)
- **Time-to-result** per case
- **Customer trust signals**: refund rate on declined cases, repeat/referral rate
- **Revenue per case** vs. pricing tier accuracy

---

## 10. Risks

| Risk | Mitigation |
|---|---|
| Mistaken for a recovery scam | Lead marketing with offline-only architecture, proof-of-ownership gating, no-recovery-no-fee model |
| LLM accidentally exposed to real secret material | Strict whitelist-based prompt construction, enforced in orchestrator, code-reviewed |
| Overpromising success rates | Built-in probability estimator shown before any job runs; transparent tiering |
| Hardware limitations (8GB RAM, CPU-only) | Offload heavy password cases to optional cloud-assisted tier rather than overclaiming local capability |
| Legal/regulatory exposure | Signed engagement agreements, audit logs, ownership-verification step before deep cracking attempts |

---

## 11. Roadmap & Milestones

**Week 1–2**: Seed-phrase mode — Rust checksum/derivation engine, fuzzy matcher, CLI prototype
**Week 3–4**: Password/keystore mode — Hashcat/btcrecover wrapper, AI wordlist generation
**Week 4 milestone**: Write comprehensive README (setup, usage, architecture, demo, freelance pitch)
**Week 5**: Interview layer integration, unified orchestrator, probability/runtime estimator
**Week 6**: Next.js frontend, pricing/business logic, signed-engagement flow
**Post-launch**: Cloud-assisted GPU tier, multi-language wordlist support, B2B white-label exploration

---

## 12. Open Questions

- Self-serve automated tier vs. white-glove human-reviewed tier — final pricing split
- KYC/ownership-verification process for higher-value cases (legal/compliance design needed)
- Jurisdictional considerations for operating a paid recovery service from Nigeria serving US/UK clients

---

*Product: Mnemos — built under Zexlabs.*
*"Built by red teamers. Secured before it ships."*
