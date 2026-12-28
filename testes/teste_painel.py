"""Rodar na raiz: python -m unittest discover -s testes -p "teste_*.py" """
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "skills" / "cade-meu-curso"
sys.path.insert(0, str(SKILL / "scripts"))
import painel  # noqa: E402

CASOS = json.loads((RAIZ / "testes" / "casos.json").read_text(encoding="utf-8"))


def rodar(*args):
    return subprocess.run([sys.executable, str(SKILL / "scripts" / "painel.py"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


class Juncao(unittest.TestCase):
    def test_casos(self):
        for caso in CASOS:
            with self.subTest(caso["nome"]):
                itens, recusados = [], 0
                for lote in caso["lotes"]:
                    r = painel.juntar(itens, lote)
                    itens, recusados = r["itens"], recusados + r["recusados"]
                self.assertEqual(len(itens), len(caso["espera"]))
                for item, espera in zip(itens, caso["espera"]):
                    self.assertEqual({k: item.get(k) for k in espera}, espera)
                self.assertEqual(recusados, caso.get("recusados", 0))

    def test_repetir_a_busca_nao_duplica(self):
        for caso in CASOS:
            if any(isinstance(x, dict) and x.get("corrigir") for lote in caso["lotes"] for x in lote):
                continue
            with self.subTest(caso["nome"]):
                itens = []
                for lote in caso["lotes"] * 2:
                    itens = painel.juntar(itens, lote)["itens"]
                self.assertEqual(len(itens), len(caso["espera"]))


class Comandos(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)

    def achados(self, d):
        a = self.p / "achados.json"
        a.write_text(json.dumps(d), encoding="utf-8")
        return a

    def test_painel_recebe_os_dados_sem_abrir_script(self):
        nome = "</script><script>alert(1)</script> \\1 \\g<0>"
        r = rodar("juntar", self.achados([{"nome": nome, "senha": "segredo123"}]), "--pasta", self.p, "--ate", "2024-05-01")
        self.assertEqual(r.returncode, 0, r.stderr)
        pagina = (self.p / "painel.html").read_text(encoding="utf-8")
        dados = json.loads(re.search(r'id="dados">(.*?)</script>', pagina, re.S)[1])
        self.assertEqual(dados["itens"][0]["nome"], nome)
        self.assertEqual(dados["ultima_busca"], "2024-05-01")
        self.assertNotIn("segredo123", pagina)

    def test_atualizacao_soma_e_guarda_a_versao_anterior(self):
        rodar("juntar", self.achados([{"nome": "A"}]), "--pasta", self.p, "--ate", "2024-05-01", "--caixa", "X@y.com")
        rodar("juntar", self.achados([{"nome": "B"}]), "--pasta", self.p)
        d = json.loads((self.p / "dados.json").read_text(encoding="utf-8"))
        self.assertEqual([i["nome"] for i in d["itens"]], ["A", "B"])
        self.assertEqual((d["ultima_busca"], d["caixas"]), ("2024-05-01", ["x@y.com"]))
        self.assertTrue((self.p / "dados-anterior.json").exists())

    def test_entrada_ruim_nao_altera_nada(self):
        rodar("juntar", self.achados([{"nome": "A"}]), "--pasta", self.p)
        antes = (self.p / "dados.json").read_bytes()
        ruim = self.p / "ruim.json"
        for conteudo, extra in (("{quebrado", []), ('{"x":1}', []), ("[]", ["--ate", "2999-01-01"]), ("[]", ["--ate", "ontem"])):
            ruim.write_text(conteudo, encoding="utf-8")
            r = rodar("juntar", ruim, "--pasta", self.p, *extra)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("ERRO", r.stderr)
        self.assertEqual((self.p / "dados.json").read_bytes(), antes)

    def test_mbox(self):
        def msg(de, assunto, data, corpo, extra=""):
            return (f"From x@y Thu Jan  1 00:00:00 2024\nFrom: {de}\nTo: maria+pao@exemplo.com\nSubject: {assunto}\n"
                    f"Date: {data}\nMessage-ID: <{abs(hash(assunto))}@x>\n{extra}Content-Type: text/html; charset=utf-8\n\n{corpo}\n\n")
        c = self.p / "c.mbox"
        c.write_text(
            msg("Hotmart <no@mail.hotmart.com>", "Oi", "Mon, 18 Mar 2024 10:00:00 -0300",
                '<style>x</style><p>Curso de Pão</p><a href="https://a.com/?x=1&amp;y=2">ver</a>', "X-GM-THRID: 255\n")
            + msg("Loja <a@loja.com>", "=?utf-8?b?UmVlbWJvbHNvIGNvbmNsdcOtZG8=?=", "Tue, 19 Mar 2024 10:00:00 -0300", "ok")
            + msg("Ana <ana@nothotmart.com>", "Almoço domingo", "Tue, 19 Mar 2024 10:00:00 -0300", "oi")
            + msg("Kiwify <a@kiwify.com.br>", "Compra", "Tue, 19 Mar 2019 10:00:00 -0300", "velho")
            + msg("Kiwify <a@kiwify.com.br>", "Compra sem data", "xx", "corpo"), encoding="utf-8", newline="\n")
        r = rodar("mbox", c, "--saida", self.p / "s.json", "--desde", "2020-01-01")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("5 e-mails lidos, 3 candidatos, 0 ilegíveis", r.stdout)
        s = json.loads((self.p / "s.json").read_text(encoding="utf-8"))
        h = next(x for x in s if "hotmart" in x["de"])
        self.assertEqual((h["conversa_gmail"], h["links"], h["para"]), ("ff", ["https://a.com/?x=1&y=2"], "maria+pao@exemplo.com"))
        self.assertEqual(h["trecho"], "Curso de Pão ver")
        self.assertIn("Reembolso concluído", [x["assunto"] for x in s])


class Conteudo(unittest.TestCase):
    def test_skill_e_plataformas(self):
        t = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        cab = t.split("---")[1]
        self.assertIn("name: cade-meu-curso\n", cab)
        self.assertLessEqual(len(re.search(r"description: (.*)", cab)[1]), 1024)
        for link in re.findall(r"\]\((references/[^)]+)\)", t):
            self.assertTrue((SKILL / link).exists(), link)
        ds = [d for p in painel.ler_json(SKILL / "references" / "plataformas.json") for d in p["dominios"]]
        self.assertEqual(len(ds), len(set(ds)))

    def test_exemplo_do_formato_e_aceito(self):
        t = (SKILL / "references" / "formato.md").read_text(encoding="utf-8")
        d = json.loads(re.search(r"```json\n(.*?)```", t, re.S)[1])["itens"][0]
        n = painel.normalizar(d)
        self.assertEqual({k: n[k] for k in d}, d)
        self.assertEqual(set(d), set(painel.CAMPOS))


if __name__ == "__main__":
    unittest.main()
