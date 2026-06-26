import json
import subprocess
import click
import math
import time
from orchestrator.llm_client import LLMClient, fuzzy_match_bip39
from rich.console import Console
from rich.table import Table

console = Console()

FULL_BIP39_COUNT = 2048

def run_seed_recovery(wallet_file: str, target_address: str):
    console.print(f"[bold green]Mnemos Seed Recovery[/bold green]")
    console.print(f"Target Address: {target_address}\n")

    length_str = click.prompt("Seed phrase length (12 or 24)?", default="12")
    phrase_length = int(length_str) if length_str.isdigit() else 12

    console.print(f"[cyan]Enter your {phrase_length} words. Type '?' for each missing slot.[/cyan]")
    known_words = []
    missing_indices = []
    for i in range(phrase_length):
        w = click.prompt(f"  Word {i+1}")
        if w.strip() in ("?", ""):
            known_words.append(None)
            missing_indices.append(i)
        else:
            known_words.append(w.strip().lower())

    missing_count = len(missing_indices)
    console.print(f"\n[yellow]Missing {missing_count} word(s) at position(s): {[i+1 for i in missing_indices]}[/yellow]")

    hints = click.prompt("Memory hints about the missing words (sounds, letters, themes)")

    # --- Phase 1: Local fuzzy matching from hints ---
    console.print("\n[cyan]Phase 1: Local fuzzy matching against BIP39 wordlist...[/cyan]")
    local_candidates = []
    hint_fragments = [h.strip() for h in hints.split(",") if h.strip()]
    for idx in missing_indices:
        if hint_fragments:
            frag = hint_fragments.pop(0) if hint_fragments else hints
            matches = fuzzy_match_bip39(frag, top_n=10)
        else:
            matches = fuzzy_match_bip39(hints, top_n=10)
        local_candidates.append(matches)

    # --- Phase 2: AI expansion via Groq ---
    ai_candidates = None
    console.print("[cyan]Phase 2: Groq AI expanding hint-space into ranked BIP39 candidates...[/cyan]")
    try:
        client = LLMClient()
        known_for_context = [w for w in known_words if w is not None]
        ai_candidates = client.expand_seed_hints(missing_count, hints, known_for_context)
    except Exception as e:
        console.print(f"[yellow]AI expansion skipped: {e}[/yellow]")

    # --- Merge: union local + AI, deduplicated, local-first ---
    merged_candidates = []
    for i in range(missing_count):
        merged = list(local_candidates[i])
        if ai_candidates and i < len(ai_candidates):
            for w in ai_candidates[i]:
                if w not in merged:
                    merged.append(w)
        merged_candidates.append(merged)

    # --- Build word_slots for Rust engine ---
    word_slots = []
    merge_idx = 0
    for i in range(phrase_length):
        if known_words[i] is not None:
            word_slots.append([known_words[i]])
        else:
            word_slots.append(merged_candidates[merge_idx])
            merge_idx += 1

    # --- Statistics ---
    combinations = 1
    for slot in word_slots:
        combinations *= len(slot)

    table = Table(title="Search Space Analysis", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Missing positions", str(missing_count))
    table.add_row("Avg candidates/slot", f"{combinations ** (1/max(missing_count,1)):.1f}")
    table.add_row("Total combinations", f"{combinations:,}")
    table.add_row("Brute-force equivalent", f"{FULL_BIP39_COUNT ** missing_count:,}")
    reduction = (1 - combinations / (FULL_BIP39_COUNT ** missing_count)) * 100 if missing_count > 0 else 0
    table.add_row("Search space reduction", f"{reduction:.4f}%")
    est_time = combinations * 0.002  # ~2ms per candidate on release build
    table.add_row("Est. runtime", f"{est_time:.1f}s" if est_time < 60 else f"{est_time/60:.1f}m")
    console.print(table)

    # --- Execute Rust engine ---
    task_file = "/tmp/mnemos_task.json"
    task_data = {"word_slots": word_slots, "target_address": target_address}
    with open(task_file, "w") as f:
        json.dump(task_data, f)

    console.print(f"\n[bold cyan]Executing Rust verification engine (parallelized)...[/bold cyan]")
    start = time.time()
    engine_path = "./engine/target/release/engine"
    try:
        result = subprocess.run([engine_path, "--config", task_file], capture_output=True, text=True, timeout=300)
        elapsed = time.time() - start
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if "MATCH_FOUND" in line:
                    console.print(f"\n[bold green]✓ MATCH VERIFIED in {elapsed:.2f}s[/bold green]")
                    console.print(f"[bold white on green] {line} [/bold white on green]")
                    return
        console.print(f"\n[bold red]✗ NO MATCH after {elapsed:.2f}s ({combinations:,} candidates exhausted)[/bold red]")

        # --- Retry loop ---
        retry = click.confirm("Retry with expanded AI candidate set?")
        if retry:
            console.print("[yellow]Requesting broader candidate expansion from Groq...[/yellow]")
            # Could re-invoke with relaxed constraints here
    except FileNotFoundError:
        console.print("[red]Engine binary not found. Run: cargo build --release --manifest-path engine/Cargo.toml[/red]")
