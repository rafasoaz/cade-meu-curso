# Cadê Meu Curso?

Comprou um curso e nunca acessou? Não lembra nem o nome, nem com qual e-mail entrou?

Esta skill faz a sua IA varrer o seu e-mail, achar os cursos, e-books e materiais que você comprou e montar um painel com tudo. É gratuita e de código aberto.

![Painel com cursos de exemplo, em ordem cronológica](exemplo/painel.png)

As compras da imagem são fictícias. Para mexer no painel de exemplo, baixe o projeto e abra `exemplo/painel.html`.

## O que aparece em cada compra

- Nome, autor, área, plataforma e data
- Link para a área de membros, ou para o e-mail quando o material veio direto nele
- E-mail exato usado na compra, inclusive aqueles com `+apelido`
- Assunto da mensagem, número do pedido e valor
- Situação: confirmada, a conferir, reembolsada ou gratuita

No painel você filtra por área, autor, data, plataforma e forma de entrega. Também favorita, fixa, renomeia, anota, arquiva, exclui e cadastra à mão.

## Como instalar

**Claude Code, Codex, Cursor e outros agentes com terminal**

```
npx skills add rafasoaz/cade-meu-curso
```

Depois peça: *"Use a skill Cadê Meu Curso e ache tudo o que eu já comprei."*

**Aplicativo do Claude**

[Baixe o projeto](https://github.com/rafasoaz/cade-meu-curso/archive/refs/heads/main.zip), descompacte, compacte só a pasta `skills/cade-meu-curso` e envie o arquivo na área de skills das configurações. Ligue também o conector do seu e-mail.

**ChatGPT, Gemini e outros chats**

Ligue o e-mail à conta, se o seu plano permitir. Baixe o projeto, anexe `SKILL.md` e os três arquivos da pasta `references`, que ficam em `skills/cade-meu-curso`, e escreva:

> Siga o SKILL.md. Varra o meu e-mail e responda com o JSON dos itens encontrados.

Abra `skills/cade-meu-curso/assets/painel.html` no navegador, clique em **Buscar novos** e cole a resposta.

**Sua IA não lê e-mail?**

Exporte a caixa do Gmail pelo [Google Takeout](https://takeout.google.com) e rode no seu computador (precisa do [Python](https://www.python.org/downloads/)):

```
python skills/cade-meu-curso/scripts/painel.py mbox "caixa.mbox" --saida candidatos.json
```

O comando separa os e-mails com cara de compra. Anexe `candidatos.json` na conversa no lugar do e-mail e apague o arquivo quando terminar.

## Como atualizar

Clique em **Buscar novos**. O painel monta o pedido com a data da última busca, e você manda para a sua IA. Ela procura dali até hoje e junta o que achar, sem mexer nos seus favoritos e anotações.

Na mesma janela há o pedido para atualizar toda semana. Funciona se a sua IA souber agendar tarefas.

## Privacidade

- O painel é um arquivo no seu computador. Ele não envia dados e não se conecta a nada: a própria página bloqueia conexões.
- A IA que você usar vai ler os seus e-mails. Valem as regras de privacidade dela.
- A skill manda a IA só ler, sem apagar nem enviar nada, e não copiar senhas. O painel descarta qualquer campo de senha.
- O painel pronto mostra seus e-mails e suas compras. Não publique.

## Limites

- Só aparece o que ainda está no seu e-mail. Mensagem apagada não volta.
- A IA pode errar ou deixar passar. O que ficou em dúvida vai para a lista "A conferir".
- Favoritos e anotações ficam no navegador em que você abriu o painel. Para trocar de computador, use **Cópia de segurança**.

## Para quem quer mexer

Python 3.9 ou mais novo, sem dependências. Os testes usam também o Node 22.

```
python -m unittest discover -s testes -p "teste_*.py"
node --test testes/paridade.test.mjs
```

Falta uma plataforma? Inclua em `skills/cade-meu-curso/references/plataformas.json`.

Licença [MIT](LICENSE). Projeto independente, sem vínculo com as plataformas citadas.
