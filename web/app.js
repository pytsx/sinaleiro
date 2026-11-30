const lista = document.querySelector("#lista");
const aviso = document.querySelector("#aviso");
const form = document.querySelector("#cadastro");
const rota = "/api/semaforos";
let editando = null;

// Restaura o formulário ao modo de criação depois de salvar, cancelar ou excluir.
function novoCadastro() {
  editando = null;
  form.reset();
  form.querySelector("button").textContent = "Cadastrar";
}

// Concentra as chamadas HTTP e converte respostas de erro em mensagens para a interface.
async function requisitar(url, metodo = "GET", dados) {
  const resposta = await fetch(url, {
    method: metodo,
    headers: dados ? {"Content-Type": "application/json"} : {},
    body: JSON.stringify(dados)
  });
  if (resposta.status === 204) return;
  const json = await resposta.json();
  if (!resposta.ok) throw new Error(typeof json.detail === "string" ? json.detail : json.erro || "Confira os dados e tente novamente.");
  return json;
}

// Instancia um cartão e conecta seus controles às operações REST do recurso.
function criarCartao(sinal) {
  const cartao = document.querySelector("#modelo").content.firstElementChild.cloneNode(true);
  cartao.id = sinal.id;
  cartao.querySelector(".editar").onclick = () => {
    editando = sinal.id;
    form.elements.nome.value = cartao.querySelector("h2").textContent;
    form.elements.intervalo.value = cartao.dataset.intervalo;
    form.querySelector("button").textContent = "Salvar";
    form.elements.nome.focus();
  };
  cartao.querySelector(".excluir").onclick = async () => {
    try {
      await requisitar(rota + "/" + sinal.id, "DELETE");
      if (editando === sinal.id) novoCadastro();
      aviso.textContent = "Semáforo excluído.";
    } catch (erro) { aviso.textContent = erro.message; }
  };
  lista.append(cartao);
  return cartao;
}

// Cada leitura traz o estado compartilhado, inclusive as mudanças feitas em outro navegador.
// Consulta o estado remoto, reflete alterações de outras abas e agenda a leitura seguinte.
async function acompanhar() {
  try {
    const sinais = await requisitar(rota);
    for (const filho of [...lista.childNodes]) {
      if (!sinais.some(s => s.id === filho.id)) filho.remove();
    }
    if (!sinais.length) lista.textContent = "Nenhum semáforo cadastrado.";
    for (const sinal of sinais) {
      const cartao = document.getElementById(sinal.id) || criarCartao(sinal);
      cartao.dataset.intervalo = sinal.intervalo;
      cartao.querySelector("h2").textContent = sinal.nome;
      cartao.querySelector(".fase").textContent = sinal.cor;
      // O TID identifica a thread no servidor. O contador avança quando ela troca a cor.
      cartao.querySelector(".dados").textContent = `Thread ${sinal.tid} · ${sinal.trocas} trocas · ${sinal.intervalo} s por cor`;
      // Somente a lâmpada correspondente à fase recebida ganha brilho total.
      for (const luz of cartao.querySelectorAll("[data-cor]")) {
        luz.classList.toggle("ativa", luz.dataset.cor === sinal.cor);
      }
    }
    if (editando && !sinais.some(s => s.id === editando)) novoCadastro();
    if (aviso.dataset.offline) {
      aviso.textContent = "";
      delete aviso.dataset.offline;
    }
  } catch (erro) {
    aviso.dataset.offline = "1";
    aviso.textContent = "Painel sem atualização. Tentando reconectar…";
  }
  // A próxima consulta começa após a resposta para evitar leituras sobrepostas.
  setTimeout(acompanhar, 500);
}

// O formulário escolhe POST ou PUT de acordo com o recurso atualmente selecionado.
form.onsubmit = async evento => {
  evento.preventDefault();
  const dados = {nome: form.elements.nome.value.trim(), intervalo: Number(form.elements.intervalo.value)};
  const botao = form.querySelector("button");
  botao.disabled = true;
  try {
    // O formulário cadastra com POST ou atualiza o semáforo selecionado com PUT.
    await requisitar(editando ? rota + "/" + editando : rota, editando ? "PUT" : "POST", dados);
    aviso.textContent = editando ? "Semáforo atualizado." : "Semáforo cadastrado.";
    novoCadastro();
  } catch (erro) { aviso.textContent = erro.message; }
  finally { botao.disabled = false; }
};
acompanhar();
