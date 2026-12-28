# Como buscar

Os exemplos usam a sintaxe do Gmail. No Outlook ou em outro conector, faça a busca equivalente (remetente, assunto, anexo, data). Se o conector só aceitar palavras simples, faça uma busca por palavra.

Se um resultado bater no limite do conector ou parar de paginar, divida por ano: `after:2021/01/01 before:2022/01/01`.

## Passada 1: plataformas

Uma busca para cada plataforma de `plataformas.json`, com todos os domínios dela:

```
from:(hotmart.com OR hotmart.com.br)
```

Se vier propaganda demais, some os termos da passada 2. Não descarte a plataforma por causa disso.

Muito curso é vendido em uma plataforma e entregue em outra (vendido na Guru, aulas na Memberkit). São dois e-mails do mesmo produto: registre um item só, com a plataforma da venda, o link da área de membros e a outra plataforma em `observacao`.

## Passada 2: assunto

Pega quem vende por site próprio.

```
subject:("compra aprovada" OR "pagamento aprovado" OR "compra confirmada" OR "pedido confirmado" OR "pagamento confirmado")
subject:("acesso liberado" OR "seu acesso" OR "dados de acesso" OR "acesse seu curso" OR "área de membros" OR "área do aluno")
subject:("bem-vindo" OR "bem-vinda" OR "boas-vindas") (curso OR aula OR mentoria OR comunidade OR treinamento)
subject:(matrícula OR inscrição) (curso OR confirmada)
subject:(reembolso OR reembolsado OR estorno OR estornado OR chargeback OR "compra cancelada")
subject:("order confirmation" OR receipt OR "your purchase" OR "you're enrolled" OR refund) (course OR ebook OR download OR lesson)
```

## Passada 3: entrega direta no e-mail

```
subject:(ebook OR "e-book" OR apostila OR planilha OR template OR material) (compra OR pedido OR download)
"baixar agora" (compra OR pedido)
has:attachment filename:pdf (ebook OR "e-book" OR apostila) (compra OR pedido)
from:(paypal.com OR stripe.com OR mercadopago.com OR pagseguro.com.br OR asaas.com) (curso OR ebook OR mentoria)
```

## Depois das três

- **Apelidos:** olhe o destinatário dos achados. Se aparecer `nome+apelido@`, busque cada apelido: `to:nome+apelido@gmail.com`.
- **Remetentes novos:** para cada produtor ou plataforma que apareceu e não estava na lista, busque pelo domínio dele. Costuma trazer o acesso, a troca de portal e o reembolso.
- **Reembolsos:** cruze cada reembolso com a compra, pelo número do pedido.

## Link que abre o e-mail

- **Gmail:** `https://mail.google.com/mail/?authuser=CAIXA#all/ID`, com o id da conversa em hexadecimal, como a API devolve. Só com o Message-ID: `https://mail.google.com/mail/?authuser=CAIXA#search/rfc822msgid%3AMESSAGE-ID`, sem os sinais `<` e `>` e com os caracteres especiais codificados.
- **Outlook:** o campo `webLink` da mensagem.
- **Outros:** deixe vazio. O assunto, o remetente e a data bastam para achar.
