# Sinaleiro | Trabalho V2

Projeto de sistemas distribuídos para apresentação em dupla em 30/11/2026. O painel acompanha semáforos de locais independentes. O diferencial é poder alterar o tempo de um semáforo ao vivo e observar os demais continuarem em seus próprios ritmos.

## Executar

Com Python 3.10 ou superior, abra um terminal na pasta do projeto e execute:

```sh
python -m pip install -r requirements.txt
python run.py
```

Abra o [painel](http://localhost:8000) e a [documentação interativa do FastAPI](http://localhost:8001/docs). Ctrl+C encerra os serviços. A API começa com dois semáforos, Praça Central e Rua da Estação, com intervalos de 2 e 3 segundos por cor.

## Roteiro da apresentação

1. Mostre os dois cartões. Compare os identificadores de thread e observe as lâmpadas e os contadores durante seis segundos. Apenas a cor ativa fica iluminada. A sequência é verde, amarelo e vermelho.
2. Cadastre um semáforo com intervalo de 1 segundo. Mostre o novo identificador e observe o contador avançar mais rápido.
3. Clique em **Editar** nesse cartão, mude o intervalo para 5 segundos e salve. A thread mantém seu identificador e passa a esperar o novo intervalo. Os outros semáforos seguem normalmente.
4. Abra o painel em uma segunda aba. Ambas consultam o mesmo estado. Exclua o semáforo criado e acompanhe sua remoção nas duas abas.
5. Em `/docs`, use **Try it out** para executar uma operação e mostrar o JSON e o código HTTP.

## API RESTful

| Método | Rota | Operação | Sucesso |
| --- | --- | --- | --- |
| GET | /api/semaforos | Lista os estados atuais | 200 |
| POST | /api/semaforos | Cadastra e inicia uma thread | 201 |
| GET | /api/semaforos/{id} | Consulta um semáforo | 200 |
| PUT | /api/semaforos/{id} | Define nome e intervalo | 200 |
| DELETE | /api/semaforos/{id} | Encerra a thread e exclui o semáforo | 204 |

POST e PUT recebem, por exemplo, `{"nome":"Rua das Flores","intervalo":4}`. O intervalo aceita valores inteiros de 1 a 60 segundos. Copie o campo `id` da resposta do POST para consultar, atualizar ou excluir o recurso. A API retorna 404 para ID inexistente, 422 para cadastro inválido e 409 ao atingir o limite de 32 semáforos.

## Diagrama do sistema distribuído

```text
Navegadores da turma
        |
        | HTTP (arquivos do painel e operações REST)
        v
Servidor da interface (frontend.py, porta 8000)
        |
        | HTTP /api/semaforos
        v
API FastAPI (api.py, porta 8001)
        |
        +-- Semáforo da Praça    [estado em memória + thread própria]
        +-- Semáforo da Estação  [estado em memória + thread própria]
        +-- Outros cadastrados   [uma thread por semáforo]
```

## Decisões da dupla

- **Concorrência visível.** Em `simulation.py`, cada semáforo tem uma `threading.Thread` que espera seu intervalo e incrementa o contador de trocas. A cor corresponde à posição do contador na sequência. A espera libera o processador para as outras tarefas. Uma `Condition` protege as leituras e alterações e acorda a thread quando o intervalo muda ou o semáforo é excluído.
- **Interface simples.** HTML, CSS e JavaScript em `web/` exibem o estado consultado a cada meio segundo. Fechar o navegador mantém os relógios funcionando no servidor.
- **Estado em memória.** Uma única instância da API é suficiente para a apresentação. Reiniciar a API restaura os dois exemplos iniciais. O limite de cadastros restringe a quantidade de threads.
- **Distribuição.** O servidor do painel encaminha as chamadas por HTTP para o endereço definido em `ENGINE_URL`. Cada processo pode executar em um computador diferente.

## Proposta de implantação em nuvem

Hospedar a API em uma VM privada e a interface em uma VM de entrada na mesma rede, por exemplo em duas instâncias EC2. Copiar o projeto e instalar as dependências na VM da API. Estes comandos para Linux também servem para demonstrar o arranjo em duas máquinas da rede da turma:

```sh
# VM da API
HOST=0.0.0.0 PORT=8001 python api.py

# VM da interface (substitua o endereço pelo IP privado da API)
HOST=0.0.0.0 PORT=8000 ENGINE_URL=http://10.0.0.10:8001 python frontend.py
```

Na nuvem, publicar o painel em um domínio com HTTPS por meio de um proxy reverso na frente da porta 8000. Liberar a porta 8001 apenas para a VM da interface. Os colegas acessariam o mesmo painel por URL, mesmo com o computador da dupla desligado.

Para atender mais espectadores, replicar a interface atrás de um balanceador. Para aumentar o número de semáforos, distribuir os IDs entre motores e registrar qual motor controla cada ID. Cada relógio precisa ter um único responsável. Essa divisão e a persistência em banco seriam evoluções da versão em memória. A entrega inclui a proposta de implantação.
