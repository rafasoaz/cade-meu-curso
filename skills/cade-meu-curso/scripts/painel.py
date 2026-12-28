#!/usr/bin/env python3
"""Cadê Meu Curso: junta os achados e gera o painel. Só usa a biblioteca padrão do Python.

  painel.py juntar achados.json --pasta PASTA [--ate AAAA-MM-DD] [--caixa EMAIL ...]
  painel.py gerar --pasta PASTA
  painel.py mbox caixa.mbox --saida candidatos.json [--desde AAAA-MM-DD]
"""
import argparse
import datetime as dt
import html
import json
import mailbox
import os
import re
import shutil
import sys
import unicodedata
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SEM_NOME = "Produto a identificar"
CAMPOS = ["nome", "autor", "plataforma", "area", "tipo", "entrega", "data", "situacao", "data_reembolso",
          "valor", "email_compra", "caixa", "link_acesso", "origem_link", "assunto", "remetente", "link_email",
          "id_mensagem", "pedido", "dica_senha", "observacao"]
OPCOES = {
    "tipo": ["curso", "ebook", "material", "comunidade", "mentoria", "evento", "assinatura", "ferramenta", "outro"],
    "entrega": ["desconhecida", "area_de_membros", "email"],
    "situacao": ["a_conferir", "gratuito", "confirmada", "reembolsada"],
    "origem_link": ["", "oficial", "email", "inferido"],
}
PADRAO = {"tipo": "outro", "entrega": "desconhecida", "situacao": "a_conferir", "origem_link": ""}


# Regras de junção. São as mesmas de assets/painel.html: mudou aqui, muda lá (testes/paridade confere).
def texto(v):
    return str(v).strip() if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""


def slug(v):
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", texto(v))).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def data_valida(v):
    s = texto(v)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s) or s < "1000":
        return ""
    try:
        return dt.date.fromisoformat(s).isoformat()
    except ValueError:
        return ""


def link_valido(v):
    s = texto(v)
    return s if re.fullmatch(r"https?://[^\s\"'<>\\]+", s, re.I) else ""


def normalizar(bruto):
    if not isinstance(bruto, dict):
        return None
    i = {c: texto(bruto.get(c)) for c in CAMPOS}
    for c, ops in OPCOES.items():
        if i[c] not in ops:
            i[c] = PADRAO[c]
    for c in ("data", "data_reembolso"):
        i[c] = data_valida(i[c])
    for c in ("link_acesso", "link_email"):
        i[c] = link_valido(i[c])
    for c in ("email_compra", "caixa"):
        i[c] = i[c].lower()
    i["id"] = slug(bruto.get("id"))
    if not (i["nome"] or i["pedido"] or i["assunto"] or (i["id"] and bruto.get("corrigir") is True)):
        return None
    i["nome"] = i["nome"] or SEM_NOME
    return i


def id_base(i):
    return "-".join([slug(i["plataforma"]) or "sem-plataforma", slug(i["pedido"]) or i["data"] or "sem-data",
                     slug(i["nome"])[:48] or "item"])


def nome_de(i):
    return "" if i["nome"] == SEM_NOME else slug(i["nome"])


def mesma(a, b):
    na, nb = nome_de(a), nome_de(b)
    nomes = na == nb or not na or not nb
    if a["id_mensagem"] and a["id_mensagem"] == b["id_mensagem"] and nomes:
        return True
    if slug(a["plataforma"]) != slug(b["plataforma"]):
        return False
    if a["pedido"] and b["pedido"]:
        return slug(a["pedido"]) == slug(b["pedido"]) and nomes
    ea, eb = a["email_compra"], b["email_compra"]
    return bool(na) and na == nb and (ea == eb or not ea or not eb)


def achar(itens, n):
    if n["id"]:  # com id informado, só o id vale
        return next((i for i in itens if i["id"] == n["id"]), None)
    c = [i for i in itens if mesma(i, n)]
    if len(c) < 2:
        return c[0] if c else None
    for i in c:
        if n["id_mensagem"] and i["id_mensagem"] == n["id_mensagem"] and nome_de(i) == nome_de(n):
            return i
    return next((i for i in c if id_base(i) == id_base(n)), None)


def fundir(v, n, corrigir):
    if corrigir:
        for c in corrigir:
            v[c] = n[c]
        return
    peso = OPCOES["situacao"].index
    if peso(n["situacao"]) > peso(v["situacao"]):
        v["situacao"] = n["situacao"]
    if n["data"] and (not v["data"] or n["data"] < v["data"]):
        v["data"] = n["data"]
    if n["nome"] != SEM_NOME and v["nome"] == SEM_NOME:
        v["nome"] = n["nome"]
    if n["link_acesso"]:
        v["link_acesso"], v["origem_link"] = n["link_acesso"], n["origem_link"]
    if v["tipo"] == "outro":
        v["tipo"] = n["tipo"]
    if v["entrega"] == "desconhecida":
        v["entrega"] = n["entrega"]
    for c in CAMPOS:
        v[c] = v[c] or n[c]


def juntar(base, novos):
    itens = [dict(i) for i in base]
    criados = atualizados = recusados = 0
    for bruto in novos:
        n = normalizar(bruto)
        if not n:
            recusados += 1
            continue
        v = achar(itens, n)
        if v:
            antes = dict(v)
            corrigir = n["id"] == v["id"] and bruto.get("corrigir") is True
            fundir(v, n, [c for c in CAMPOS if c in bruto] if corrigir else [])
            atualizados += v != antes
            continue
        if bruto.get("corrigir") is True:
            recusados += 1
            continue
        raiz = n["id"] or id_base(n)
        usados, novo_id, k = {i["id"] for i in itens}, raiz, 2
        while novo_id in usados:
            novo_id, k = f"{raiz}-{k}", k + 1
        n["id"] = novo_id
        itens.append(n)
        criados += 1
    return {"itens": itens, "criados": criados, "atualizados": atualizados, "recusados": recusados}


def ler_json(caminho):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"ERRO: {caminho} não é um JSON válido (linha {e.lineno}). Nada foi alterado.")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"ERRO: não consegui ler {caminho}: {e}. Nada foi alterado.")


def gravar(caminho, conteudo):
    """Grava em arquivo temporário e troca no fim, para queda no meio não estragar o painel."""
    tmp = caminho.with_name(caminho.name + ".tmp")
    tmp.write_text(conteudo, encoding="utf-8", newline="\n")
    os.replace(tmp, caminho)


def carregar(pasta):
    arq = pasta / "dados.json"
    if not arq.exists():
        return {"versao": 1, "painel": "principal", "ultima_busca": "", "caixas": [], "itens": []}
    d = ler_json(arq)
    if not isinstance(d, dict) or not isinstance(d.get("itens"), list):
        sys.exit(f"ERRO: {arq} não tem a lista \"itens\". Nada foi alterado.")
    d["itens"] = juntar([], d["itens"])["itens"]
    return d


def montar_html(dados):
    modelo = (RAIZ / "assets" / "painel.html").read_text(encoding="utf-8")
    # "<" escapado: texto vindo de e-mail não consegue fechar a tag <script>.
    seguro = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c")
    novo, n = re.subn(r'(<script type="application/json" id="dados">).*?(</script>)',
                      lambda m: m[1] + seguro + m[2], modelo, count=1, flags=re.S)
    if n != 1:
        sys.exit("ERRO: assets/painel.html está sem o bloco de dados.")
    return novo


def cmd_juntar(a):
    pasta = Path(a.pasta)
    dados, achados = carregar(pasta), ler_json(a.achados)
    if isinstance(achados, list):
        achados = {"itens": achados}
    if not isinstance(achados, dict) or not isinstance(achados.get("itens"), list):
        sys.exit('ERRO: o arquivo de achados precisa ter a lista "itens". Nada foi alterado.')
    ate = a.ate or achados.get("ultima_busca") or ""
    if ate and (not data_valida(ate) or ate > dt.date.today().isoformat()):
        sys.exit(f"ERRO: data da busca inválida ou no futuro: {ate}. Nada foi alterado.")
    r = juntar(dados["itens"], achados["itens"])
    dados["itens"] = r["itens"]
    dados["ultima_busca"] = max(dados.get("ultima_busca") or "", ate)
    extras = achados.get("caixas") if isinstance(achados.get("caixas"), list) else []
    dados["caixas"] = sorted({c.lower() for c in [*dados.get("caixas", []), *extras, *(a.caixa or [])] if isinstance(c, str)})
    pasta.mkdir(parents=True, exist_ok=True)
    pagina = montar_html(dados)
    if (pasta / "dados.json").exists():
        shutil.copy2(pasta / "dados.json", pasta / "dados-anterior.json")
    gravar(pasta / "dados.json", json.dumps(dados, ensure_ascii=False, indent=1))
    gravar(pasta / "painel.html", pagina)
    print(f"{r['criados']} novos, {r['atualizados']} atualizados, {r['recusados']} recusados, {len(r['itens'])} no total.")
    print(f"Painel: {(pasta / 'painel.html').resolve()}")


def cmd_gerar(a):
    pasta = Path(a.pasta)
    if not (pasta / "dados.json").exists():
        sys.exit(f"ERRO: não há dados.json em {pasta}.")
    gravar(pasta / "painel.html", montar_html(carregar(pasta)))
    print(f"Painel: {(pasta / 'painel.html').resolve()}")


ASSUNTO = re.compile(
    r"compra|pedido|pagamento|acesso|reembols|estorn|boas.vindas|bem.vind|matr[ií]cula|inscri[cç]|curso|e-?book|"
    r"download|material|assinatura|recibo|comprovante|[aá]rea de (?:membros|alunos)|purchase|order|receipt|refund|"
    r"enrol|welcome|your access|course", re.I)


def dominio_conhecido(remetente, dominios):
    host = remetente.rsplit("@", 1)[-1].strip(" >\"'").lower()
    return any(host == d or host.endswith("." + d) for d in dominios)


def corpo(msg):
    parte = msg.get_body(preferencelist=("html", "plain"))
    if parte is None:
        return "", []
    try:
        bruto = parte.get_content()
    except (LookupError, UnicodeError, KeyError):
        bruto = (parte.get_payload(decode=True) or b"").decode("latin-1")
    links = [html.unescape(u) for u in re.findall(r"https?://[^\s\"'<>\\]+", bruto)]
    if parte.get_content_type() == "text/html":
        bruto = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script|head)\b.*?</\1>", " ", bruto, flags=re.S | re.I)))
    return re.sub(r"\s+", " ", bruto).strip()[:1500], list(dict.fromkeys(links))[:15]


def cmd_mbox(a):
    if a.desde and not data_valida(a.desde):
        sys.exit("ERRO: --desde precisa estar no formato AAAA-MM-DD.")
    if not Path(a.arquivo).is_file():
        sys.exit(f"ERRO: não achei {a.arquivo}.")
    plataformas = ler_json(RAIZ / "references" / "plataformas.json")
    dominios = [d for p in plataformas for d in p["dominios"]]
    caixa, achados, lidos, falhas = mailbox.mbox(a.arquivo, create=False), [], 0, 0
    leitor = BytesParser(policy=policy.default)
    for chave in caixa.iterkeys():
        lidos += 1
        try:
            # Primeiro só o cabeçalho: caixa exportada passa fácil de vários GB.
            with caixa.get_file(chave) as f:
                cab = leitor.parse(f, headersonly=True)
            de, assunto = str(cab["From"] or ""), str(cab["Subject"] or "")
            if not (dominio_conhecido(de, dominios) or ASSUNTO.search(assunto)):
                continue
            try:
                data = parsedate_to_datetime(str(cab["Date"])).date().isoformat()
            except (TypeError, ValueError):
                data = ""
            if a.desde and data and data < a.desde:
                continue
            trecho, links = corpo(leitor.parsebytes(caixa.get_bytes(chave)))
            conversa = str(cab["X-GM-THRID"] or "").strip()
            achados.append({"id_mensagem": str(cab["Message-ID"] or "").strip(), "de": de,
                            "para": str(cab["Delivered-To"] or cab["To"] or ""), "data": data, "assunto": assunto,
                            "conversa_gmail": f"{int(conversa):x}" if conversa.isdigit() else "",
                            "trecho": trecho, "links": links})
        except Exception as e:  # um e-mail malformado não pode derrubar a varredura; a contagem aparece no fim
            falhas += 1
            print(f"Aviso: e-mail {lidos} não pôde ser lido ({type(e).__name__}).", file=sys.stderr)
    achados.sort(key=lambda x: x["data"])
    gravar(Path(a.saida), json.dumps(achados, ensure_ascii=False, indent=1))
    print(f"{lidos} e-mails lidos, {len(achados)} candidatos, {falhas} ilegíveis. Arquivo: {Path(a.saida).resolve()}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Cadê Meu Curso")
    s = p.add_subparsers(required=True)
    j = s.add_parser("juntar", help="junta achados novos e refaz o painel")
    j.add_argument("achados")
    j.add_argument("--pasta", required=True)
    j.add_argument("--ate", help="data final coberta pela busca")
    j.add_argument("--caixa", action="append", help="caixa de e-mail pesquisada (pode repetir)")
    j.set_defaults(f=cmd_juntar)
    g = s.add_parser("gerar", help="refaz o painel a partir de dados.json")
    g.add_argument("--pasta", required=True)
    g.set_defaults(f=cmd_gerar)
    m = s.add_parser("mbox", help="separa candidatos de uma caixa exportada")
    m.add_argument("arquivo")
    m.add_argument("--saida", required=True)
    m.add_argument("--desde")
    m.set_defaults(f=cmd_mbox)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
