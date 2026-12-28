# Formato dos achados

```json
{
  "ultima_busca": "2026-12-28",
  "caixas": ["maria@exemplo.com"],
  "itens": [
    {
      "nome": "Pão de Fermentação Natural",
      "autor": "Helena Prado",
      "plataforma": "Hotmart",
      "area": "Culinária",
      "tipo": "curso",
      "entrega": "area_de_membros",
      "data": "2024-03-18",
      "situacao": "confirmada",
      "data_reembolso": "",
      "valor": "R$ 197,00",
      "email_compra": "maria+pao@exemplo.com",
      "caixa": "maria@exemplo.com",
      "link_acesso": "https://consumer.hotmart.com",
      "origem_link": "oficial",
      "assunto": "Compra aprovada: Pão de Fermentação Natural",
      "remetente": "noreply@hotmart.com",
      "link_email": "",
      "id_mensagem": "18e5a1b2c3d4e5f6",
      "pedido": "HP0000000001",
      "dica_senha": "Usar \"Esqueci minha senha\"",
      "observacao": ""
    }
  ]
}
```

| Campo | Regra |
|---|---|
| `nome` | Nome do produto. Sem nome no e-mail, deixe vazio e preencha `pedido` ou `assunto`: aparece como "Produto a identificar" |
| `tipo` | `curso`, `ebook`, `material`, `comunidade`, `mentoria`, `evento`, `assinatura`, `ferramenta`, `outro` |
| `entrega` | `area_de_membros`, `email`, `desconhecida` |
| `situacao` | `confirmada`, `a_conferir`, `reembolsada`, `gratuito` |
| `origem_link` | `oficial`, `email`, `inferido` ou vazio |
| `data`, `data_reembolso` | `AAAA-MM-DD`. A `data` é a da compra, nunca a do reembolso. Se só achou o reembolso, deixe `data` vazia |
| `autor` | Quem produz ou ensina. Plataforma não é autor |
| `pedido` | Número do pedido ou da transação. É o que liga o reembolso à compra |
| `id_mensagem` | Id do e-mail da compra |

Campo fora desta lista é descartado. Link que não começa com `http://` ou `https://` também.

## Como os repetidos se juntam

- Mesmo pedido na mesma plataforma, com o mesmo nome, é o mesmo item. Pedido com dois produtos vira dois itens.
- Pedidos diferentes do mesmo produto são compras diferentes. Em assinatura, registre só a primeira cobrança.
- Sem número de pedido, vale plataforma, nome e e-mail da compra. Escreva o nome sempre igual.
- Um achado novo completa o que estava vazio e troca o link pelo mais recente. A situação só avança: `a_conferir`, `gratuito`, `confirmada`, `reembolsada`.

Não informe `id` em achado novo. Ele só serve para corrigir um item que já existe:

```json
{"itens": [{"id": "hotmart-hp0000000001-pao-de-fermentacao-natural", "corrigir": true, "situacao": "confirmada"}]}
```
