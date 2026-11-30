# Apresentação do Projeto V2 — Sinaleiro

## 1. Identificação do projeto

**Nome:** Sinaleiro  
**Tema:** tecnologia e mobilidade urbana  
**Grupo:** dois alunos (preencher com os nomes dos integrantes)  
**Data de entrega e apresentação:** 30/11/2026

O Sinaleiro é um painel web para acompanhar semáforos de locais diferentes. Cada semáforo possui nome, intervalo de troca, cor atual e contador de mudanças. O usuário pode cadastrar, consultar, editar e excluir semáforos.

## 2. Objetivo e problema atendido

O projeto demonstra conceitos de sistemas distribuídos, threads, API RESTful e computação em nuvem por meio de uma simulação visual. Ele permite observar relógios independentes em execução concorrente e alterar a configuração de um deles enquanto os demais continuam funcionando.

## 3. Funcionalidade diferenciada

O diferencial é a **configuração ao vivo e independente de cada semáforo**. É possível cadastrar um sinal com um intervalo, observar seu contador avançar e depois mudar o intervalo sem reiniciar a aplicação. A thread do semáforo atualizado reinicia sua espera com a nova duração; os demais mantêm seus próprios ritmos.

## 4. API RESTful

A API foi implementada com FastAPI. O painel envia requisições HTTP e recebe dados JSON. As rotas disponíveis são:

| Método | Rota | Função |
| --- | --- | --- |
| `GET` | `/api/semaforos` | Lista os semáforos e seus estados atuais. |
| `POST` | `/api/semaforos` | Cadastra um semáforo e inicia seu relógio. Retorna `201`. |
| `GET` | `/api/semaforos/{id}` | Consulta um semáforo específico pelo identificador. |
| `PUT` | `/api/semaforos/{id}` | Atualiza o nome e o intervalo, mantendo o identificador e a thread. |
| `DELETE` | `/api/semaforos/{id}` | Encerra a thread e remove o semáforo. Retorna `204`. |

Os dados de cadastro são enviados no formato `{"nome":"Rua das Flores","intervalo":4}`. O intervalo precisa ser um número inteiro de 1 a 60 segundos. A API informa erros para dados inválidos ou identificadores inexistentes. Sua documentação interativa pode ser acessada em `/docs` na porta 8001.

## 5. Threads e concorrência

Cada semáforo possui uma `threading.Thread` própria, criada em `simulation.py`. A thread espera pelo intervalo configurado e avança o contador, que determina a fase atual na sequência verde, amarelo e vermelho. Assim, semáforos diferentes mudam em paralelo e não precisam esperar uns pelos outros.

Usamos threads para representar relógios independentes e manter a simulação ativa mesmo quando nenhum navegador está aberto. A sincronização com `Condition` protege os dados durante leituras e atualizações. Quando o intervalo muda ou o semáforo é excluído, a condição acorda a thread correspondente; na exclusão, a aplicação espera que ela termine.

O painel também usa `ThreadingHTTPServer` para tratar conexões HTTP concorrentes. Isso permite que mais de um navegador consulte o servidor ao mesmo tempo.

## 6. Sistema distribuído

A aplicação é dividida em processos que se comunicam por HTTP. O navegador acessa o servidor do painel, e este encaminha as rotas `/api/` para o serviço FastAPI. O painel e a API podem ser executados em computadores ou servidores separados; o endereço do motor é configurado por `ENGINE_URL`.

```text
+----------------------+       HTTP        +-------------------------+
| Navegador do usuário | <----------------> | Servidor do painel       |
| HTML, CSS e JavaScript|                    | frontend.py : porta 8000 |
+----------------------+                    +------------+------------+
                                                         |
                                                         | HTTP /api/semaforos
                                                         v
                                              +-------------------------+
                                              | API FastAPI             |
                                              | api.py : porta 8001     |
                                              +------------+------------+
                                                           |
                                          +----------------+----------------+
                                          |                                 |
                                          v                                 v
                                  +---------------+                 +---------------+
                                  | Semáforo A    |                 | Semáforo B    |
                                  | estado + thread|                | estado + thread|
                                  +---------------+                 +---------------+
```

No modo local, `run.py` inicia o painel e a API como processos separados no mesmo computador. Essa configuração demonstra a separação e a comunicação de rede entre os serviços. Em uma instalação distribuída, o painel pode apontar para o endereço privado da máquina que hospeda a API.

## 7. Diagrama do sistema e fluxo de dados

1. O navegador carrega os arquivos da interface no servidor do painel.
2. O JavaScript consulta `GET /api/semaforos` a cada 500 milissegundos.
3. O servidor do painel encaminha o pedido à API, que lê o estado atualizado de cada semáforo.
4. A API devolve JSON e o painel mostra as fases, os contadores e os identificadores das threads.
5. Ao cadastrar, editar ou excluir, o navegador envia `POST`, `PUT` ou `DELETE`; as outras abas refletem a mudança na consulta seguinte.

## 8. Computação em nuvem

### Hospedagem proposta

A proposta é hospedar a API em uma máquina virtual privada e o painel em uma máquina virtual de entrada, na mesma rede virtual. Por exemplo, podem ser usadas duas instâncias EC2. Um proxy reverso com HTTPS publica o endereço do painel; a porta da API fica acessível somente ao servidor do painel.

### Acesso dos usuários

Os usuários acessariam o painel por uma URL pública segura, usando um navegador. As chamadas à API passariam pelo servidor do painel e pela rede privada, sem exigir acesso público direto à porta da API.

### Vantagens da nuvem

A hospedagem em nuvem deixa o sistema acessível pela internet sem depender do computador dos integrantes, permite administrar os serviços em servidores remotos e facilita ajustar os recursos conforme a demanda. O HTTPS protege a comunicação entre usuários e o ponto de entrada.

### Crescimento para mais usuários

Para atender mais usuários, podem ser adicionadas instâncias do painel atrás de um balanceador de carga. Para distribuir mais semáforos, podem ser adicionadas instâncias de API e encaminhar cada identificador ao serviço que é responsável por ele. Cada semáforo deve ter um único responsável por avançar seu relógio. Uma evolução adicional seria guardar os dados em um banco persistente compartilhado.

A versão atual mantém os dados em memória em uma única instância da API. Por isso, reiniciar a API restaura os dois semáforos iniciais e apaga os cadastros feitos durante a execução. A implantação em nuvem é uma proposta de arquitetura, não um serviço atualmente publicado.

### Exemplo de configuração em duas máquinas Linux

Na máquina da API:

```sh
HOST=0.0.0.0 PORT=8001 python api.py
```

Na máquina do painel, substitua o IP pelo endereço privado da máquina da API:

```sh
HOST=0.0.0.0 PORT=8000 ENGINE_URL=http://10.0.0.10:8001 python frontend.py
```

## 9. Decisões técnicas

- **Python e FastAPI:** implementação direta da API e validação dos dados recebidos.
- **Estado calculado no servidor:** a API é a fonte do estado dos sinais; o navegador apenas o apresenta.
- **Uma thread por semáforo:** mantém relógios independentes e torna a concorrência visível na demonstração.
- **Sincronização com `Condition`:** protege leituras e alterações e permite acordar a thread quando sua configuração muda.
- **Serviços separados:** possibilitam executar painel e API em processos ou máquinas distintos, comunicando-se por HTTP.
- **Estado em memória na demonstração:** simplifica a execução em sala; a persistência em banco fica como evolução para uma implantação maior.
- **Limite de 32 semáforos:** restringe a quantidade de threads mantidas por uma instância nesta versão.

## 10. Como executar a demonstração

Com Python 3.10 ou superior, na pasta do projeto:

```sh
python -m pip install -r requirements.txt
python run.py
```

Abra o painel em [http://localhost:8000](http://localhost:8000) e a documentação da API em [http://localhost:8001/docs](http://localhost:8001/docs).

Roteiro sugerido:

1. Compare os dois semáforos iniciais e seus identificadores de thread. Observe as fases e os contadores por alguns segundos.
2. Cadastre um novo semáforo com intervalo de 1 segundo e veja seu contador avançar mais rapidamente.
3. Edite esse semáforo e altere o intervalo para 5 segundos. Confira que o identificador da thread permanece e que os outros sinais continuam avançando.
4. Abra o painel em outra aba. Exclua o semáforo e veja que ele desaparece nas duas abas após a próxima consulta.
5. Em `/docs`, use **Try it out** para executar uma rota e observar o JSON e o código HTTP.

## 11. Itens da entrega

1. **Sistema desenvolvido:** painel de monitoramento e gerenciamento de semáforos.
2. **Código-fonte:** arquivos Python da API, do servidor de interface e da simulação, além dos arquivos web.
3. **API RESTful funcionando:** operações de consulta, cadastro, atualização e exclusão.
4. **Demonstração das threads:** relógios independentes, contadores, identificadores e alteração de intervalo ao vivo.
5. **Diagrama do sistema distribuído:** arquitetura e comunicação HTTP apresentados acima.
6. **Demonstração ou proposta de Cloud:** implantação em duas máquinas virtuais com acesso público ao painel e API em rede privada.
7. **Explicação das decisões:** escolhas e limitações descritas nesta apresentação.

## 12. Divisão de fala da dupla

Sugestão de divisão, a ajustar aos nomes e à contribuição de cada integrante:

- **Integrante 1:** apresentar o tema, o objetivo, o painel e demonstrar as operações da API.
- **Integrante 2:** explicar as threads, mostrar a arquitetura distribuída e apresentar a proposta de nuvem e as decisões técnicas.

Ambos podem concluir explicando o diferencial: a alteração independente do intervalo de cada semáforo durante a execução.
