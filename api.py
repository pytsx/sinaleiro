"""API REST que administra semáforos e controla o ciclo de vida das threads."""
from contextlib import asynccontextmanager
import os

import uvicorn
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

from semaforo import Semaforo

# Cada processo mantém seu próprio registro. Na demonstração, todos os clientes usam a mesma API.
# O registro é compartilhado pelos pedidos atendidos por este processo da API.
semaforos = {}


# POST e PUT validam os mesmos dados. A cor e o contador são calculados no servidor.
class Cadastro(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nome: str = Field(min_length=1, max_length=60)
    intervalo: int = Field(ge=1, le=60)


def cadastrar(nome, intervalo):
    """Cria o recurso e inicia sua thread antes de publicá-lo no registro."""
    sinal = Semaforo(nome, intervalo)
    semaforos[sinal.id] = sinal
    return sinal


def buscar(id):
    """Centraliza a busca por ID e a resposta REST para recursos inexistentes."""
    if id not in semaforos:
        raise HTTPException(404, "Semáforo inexistente.")
    return semaforos[id]


@asynccontextmanager
async def lifespan(app):
    """Inicializa dados de demonstração e encerra todas as threads no shutdown."""
    # Os intervalos diferentes permitem observar duas threads avançando em ritmos distintos.
    cadastrar("Praça Central", 2)
    cadastrar("Rua da Estação", 3)
    
    try:
        yield # O bloco with do FastAPI aguarda o término do processo e então executa o código de encerramento.
    finally:
        for sinal in semaforos.values():
            sinal.encerrar()
        semaforos.clear()


app = FastAPI(title="Sinaleiro V2", lifespan=lifespan)


@app.get("/api/semaforos")
async def listar():
    """Consulta o estado de todos os semáforos exibidos no painel."""
    return [sinal.estado() for sinal in semaforos.values()]


@app.post("/api/semaforos", status_code=201)
async def criar(dados: Cadastro, response: Response):
    """Cadastra o semáforo e devolve seu endereço no cabeçalho Location."""
    # O limite controla o número de threads que o processo mantém em memória.
    if len(semaforos) >= 32:
        raise HTTPException(409, "Limite de 32 semáforos atingido.")
    sinal = cadastrar(dados.nome, dados.intervalo)
    response.headers["Location"] = f"/api/semaforos/{sinal.id}"
    return sinal.estado()


@app.get("/api/semaforos/{id}")
async def consultar(id: str):
    """Consulta a fase, o contador e o identificador da thread de um semáforo."""
    return buscar(id).estado()


@app.put("/api/semaforos/{id}")
async def atualizar(id: str, dados: Cadastro):
    """Atualiza nome e intervalo preservando o ID, a thread e o contador."""
    sinal = buscar(id)
    sinal.atualizar(dados.nome, dados.intervalo)
    return sinal.estado()


@app.delete("/api/semaforos/{id}", status_code=204)
async def excluir(id: str):
    """Encerra a thread e remove o semáforo. A resposta 204 tem corpo vazio."""
    buscar(id).encerrar()
    del semaforos[id]
    return Response(status_code=204)


if __name__ == "__main__":
    # Permite configurar o endereço e a porta sem alterar o código ao implantar.
    # Na proposta de nuvem, HOST e PORT permitem expor a API na rede privada das VMs.
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8001")))
