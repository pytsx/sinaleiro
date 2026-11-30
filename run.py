"""Inicia API e painel em processos separados para demonstrar a distribuição."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent

if __name__ == "__main__":
    # O painel encaminha /api para o processo abaixo pela mesma interface HTTP usada em rede.
    # Os dois processos locais usam o mesmo HTTP que usariam em computadores separados.
    with subprocess.Popen([sys.executable, "api.py"], cwd=root) as engine:
        try:
            subprocess.run([sys.executable, "frontend.py"], cwd=root, check=True)
        except KeyboardInterrupt:
            pass
        finally:
            engine.terminate()
