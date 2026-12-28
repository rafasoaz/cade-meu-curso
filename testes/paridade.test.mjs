// As regras de junção existem no painel (JS) e no script (Python). Aqui o mesmo caso passa nos dois. Rodar: node --test testes/paridade.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
const raiz=fileURLToPath(new URL("..",import.meta.url));
const html=readFileSync(raiz+"skills/cade-meu-curso/assets/painel.html","utf8");
const Cade=new Function(html.match(/<script id="logica">([\s\S]*?)<\/script>/)[1]+";return Cade")();
const casos=JSON.parse(readFileSync(raiz+"testes/casos.json","utf8"));
const py=process.env.PYTHON||(process.platform==="win32"?"py":"python3");
const codigo=`import sys,json
sys.path.insert(0,"skills/cade-meu-curso/scripts")
import painel
saida=[]
for caso in json.load(open("testes/casos.json",encoding="utf-8")):
    itens=[]
    for lote in caso["lotes"]*2: itens=painel.juntar(itens,lote)["itens"]
    saida.append(itens)
print(json.dumps(saida))`;
test("painel e script dão o mesmo resultado",()=>{
  const r=spawnSync(py,["-c",codigo],{cwd:raiz,encoding:"utf8"});assert.equal(r.status,0,r.stderr);
  const doPython=JSON.parse(r.stdout);
  casos.forEach((c,k)=>{let i=[];for(const l of [...c.lotes,...c.lotes])i=Cade.juntar(i,l).itens;assert.deepEqual(i,doPython[k],c.nome)});
});
test("casos esperados no painel",()=>{
  for(const c of casos){let i=[];for(const l of c.lotes)i=Cade.juntar(i,l).itens;
    assert.equal(i.length,c.espera.length,c.nome);
    c.espera.forEach((e,k)=>{for(const f in e)assert.equal(i[k][f]??null,e[f],c.nome+": "+f)})}
});
test("resposta da IA com conversa em volta",()=>{
  assert.equal(Cade.lerResposta('Aqui está:\n```json\n[{"nome":"A"}]\n```\nPronto!').itens.length,1);
  assert.throws(()=>Cade.lerResposta("não achei nada"),/Não achei/);
  assert.throws(()=>Cade.lerResposta('{"itens":[{"nome":"A"'),/cortado|Não achei/);
  assert.throws(()=>Cade.lerResposta('{"x":1}'),/itens/);
});
