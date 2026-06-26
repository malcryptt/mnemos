import click
from orchestrator.seed_mode import run_seed_recovery
from orchestrator.password_mode import run_password_recovery
from rich.console import Console

console = Console()

@click.command()
@click.option("--mode", type=click.Choice(["seed", "password"]), required=True, help="Recovery mode")
@click.option("--wallet-file", required=True, help="Path to wallet file")
@click.option("--target-address", required=False, help="Target address to verify against (proof of ownership)")
def main(mode, wallet_file, target_address):
    """Mnemos - AI-assisted Crypto Wallet Recovery"""
    if mode == "seed":
        if not target_address:
            console.print("[bold red]Error:[/bold red] --target-address is required for seed mode to execute offline verification.")
            return
        run_seed_recovery(wallet_file, target_address)
    else:
        run_password_recovery(wallet_file)

if __name__ == "__main__":
    main()
