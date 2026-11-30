"""Implementa o relógio concorrente independente de cada semáforo."""
from threading import Condition, Thread
from uuid import uuid4

CORES = ("verde", "amarelo", "vermelho")


class Semaforo:
    """Mantém o estado de um sinal e avança suas fases em uma thread dedicada."""

    def __init__(self, nome, intervalo):
        # O ID identifica o recurso e o nome da thread facilita a inspeção no servidor.
        self.id = uuid4().hex
        self.nome = nome
        self.intervalo = intervalo
        self.trocas = 0
        self.revisao = 0
        self.encerrado = False
        self.condicao = Condition()
        # Cada semáforo tem seu próprio relógio e continua avançando mesmo sem navegadores abertos.
        self.thread = Thread(target=self.executar, name=f"semaforo-{self.id[:8]}", daemon=True)
        self.thread.start()

    def executar(self):
        """Aguarda o intervalo atual e avança uma fase até receber ordem de parada."""
        with self.condicao:
            while not self.encerrado:
                revisao = self.revisao
                # A espera libera o lock para consultas e edições. Ao vencer o intervalo,
                # a thread recupera o lock e registra uma troca de cor.
                interrompido = self.condicao.wait_for(
                    lambda: self.encerrado or self.revisao != revisao,
                    timeout=self.intervalo,
                )
                if not interrompido:
                    self.trocas += 1

    def atualizar(self, nome, intervalo):
        """Atualiza os dados sob o mesmo lock usado pelo relógio e pelas consultas."""
        with self.condicao:
            self.nome = nome
            if intervalo != self.intervalo:
                self.intervalo = intervalo
                # A nova revisão acorda somente este relógio e reinicia a espera com o novo intervalo.
                self.revisao += 1
                self.condicao.notify()

    def estado(self):
        """Retorna um retrato consistente para a resposta JSON da API."""
        # A API lê cor e contador sob o mesmo lock, de modo que ambos descrevam a mesma troca.
        with self.condicao:
            return {
                "id": self.id, "nome": self.nome, "intervalo": self.intervalo,
                # O resto da divisão faz a sequência voltar ao verde após o vermelho.
                "cor": CORES[self.trocas % len(CORES)], "trocas": self.trocas,
                "tid": self.thread.native_id,
            }

    def encerrar(self):
        """Acorda a thread bloqueada e espera seu término antes de remover o recurso."""
        with self.condicao:
            self.encerrado = True
            self.condicao.notify()
        # Aguardar fora do lock permite que a thread o recupere e termine.
        self.thread.join()
