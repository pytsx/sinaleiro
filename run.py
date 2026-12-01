"""Inicia API e painel em processos separados para demonstrar a distribuição."""
import subprocess
import sys
import os
from pathlib import Path

root = Path(__file__).resolve().parent

if __name__ == "__main__":
    # O Render fornece uma única porta pública. Nela servimos o painel, que
    # encaminha as rotas /api para a API local em uma porta privada.
    if os.environ.get("RENDER"):
        env = os.environ.copy()
        env["HOST"] = "127.0.0.1"
        env["PORT"] = "8001"
        with subprocess.Popen([sys.executable, "api.py"], cwd=root, env=env) as engine:
            try:
                env = os.environ.copy()
                env["HOST"] = "0.0.0.0"
                subprocess.run([sys.executable, "frontend.py"], cwd=root, env=env, check=True)
            except KeyboardInterrupt:
                pass
            finally:
                engine.terminate()
        raise SystemExit

    # O painel encaminha /api para o processo abaixo pela mesma interface HTTP usada em rede.
    # Os dois processos locais usam o mesmo HTTP que usariam em computadores separados.
    with subprocess.Popen([sys.executable, "api.py"], cwd=root) as engine:
        try:
            subprocess.run([sys.executable, "frontend.py"], cwd=root, check=True)
        except KeyboardInterrupt:
            pass
        finally:
            engine.terminate()
