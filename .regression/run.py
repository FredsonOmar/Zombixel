"""Regressão local Godot: códigos 0 aprovado, 1 falhou, 2 bloqueado."""
import json
import re
import os
from pathlib import Path
import subprocess
import time
import shutil
import tempfile
from datetime import datetime, timezone


def comando_blender(executavel, script):
    """Evita que unittest interprete as opções do Blender como suas."""
    expressao = f"import runpy,sys; sys.argv=[{script!r}]; runpy.run_path({script!r}, run_name='__main__')"
    return [str(executavel), "--background", "--factory-startup", "--python-exit-code", "1", "--python-expr", expressao]


def _caminhos_testes(raiz, padrao):
    """Percorre testes/ e tests/: o projeto foi renomeado em 2026-11-19 e os dois layouts coexistem."""
    caminhos = []
    for nome in ("testes", "tests"):
        pasta = raiz / nome
        if pasta.is_dir():
            caminhos.extend(pasta.rglob(padrao))
    return sorted(caminhos)


def descobrir_testes(raiz):
    """Descobre somente testes executáveis; capturas não são verificações."""
    suites = []
    for caminho in _caminhos_testes(raiz, "*.gd"):
        if not (caminho.stem.endswith("_checks") or caminho.stem.endswith("_test")):
            continue
        relativo = caminho.relative_to(raiz).as_posix()
        fonte = caminho.read_text(encoding="utf-8")
        protocolo = "cement" if "CEMENT SACK GODOT:" in fonte else "masonry" if "GODOT MASONRY IMPORT FAILURES:" in fonte else "json" if "RESULT " in fonte else "checks"
        suites.append({"nome": caminho.stem, "script": relativo, "protocolo": protocolo,
                       "grafico": caminho.stem == "prototype_checks", "argumentos": [],
                       "tipo": "recursos" if caminho.stem in ("cement_sack_godot_checks", "masonry_godot_checks", "realistic_site_checks", "site_dressing_checks") else "gameplay", "motor": "godot"})
        if caminho.stem == "cart_physics_checks":
            suites.append({**suites[-1], "nome": "cart_physics_checks_loaded", "argumentos": ["--loaded"]})
    for caminho in _caminhos_testes(raiz, "*_checks.py"):
        suites.append({"nome": caminho.stem, "script": caminho.relative_to(raiz).as_posix(),
                       "protocolo": "unittest", "grafico": False, "argumentos": [],
                       "tipo": "recursos", "motor": "blender"})
    return suites


def gravar_json_atomico(caminho, dados):
    """Publica JSON completo; uma escrita interrompida preserva o arquivo anterior."""
    caminho = Path(caminho)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    with temporario.open("w", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
        arquivo.flush()
        os.fsync(arquivo.fileno())
    os.replace(temporario, caminho)


def atualizar_contagens(resumo):
    resumo["suites_concluidas"] = len(resumo["suites"])
    diagnosticos = {}
    for item in resumo["suites"]:
        classe = item.get("diagnostico", "infraestrutura")
        diagnosticos[classe] = diagnosticos.get(classe, 0) + 1
    resumo["diagnosticos"] = diagnosticos
    resumo["verificacoes"] = sum(item["verificacoes"] for item in resumo["suites"])
    resumo["verificacoes_gameplay"] = sum(item["verificacoes"] for item in resumo["suites"] if item["tipo"] == "gameplay")
    resumo["verificacoes_recursos"] = sum(item["verificacoes"] for item in resumo["suites"] if item["tipo"] == "recursos")


def selecionar_suites(raiz, suites, nomes=None, reexecutar=None):
    """Seleciona somente suítes descobertas; nunca executa comandos de relatórios."""
    if nomes is not None and reexecutar is not None:
        raise ValueError("Use seleção explícita ou reexecução, não ambas")
    if nomes is None and reexecutar is None:
        return suites
    por_nome = {}
    for suite in suites:
        por_nome.setdefault(suite["nome"], []).append(suite)
    if reexecutar is not None:
        try:
            anterior = json.loads(Path(reexecutar).read_text(encoding="utf-8"))
            if (anterior["versao"] != 1 or anterior.get("completo", True) is not True
                    or anterior["codigo"] not in (0, 1, 2)
                    or anterior["status"] not in ("aprovado", "falhou", "bloqueado")
                    or Path(anterior["projeto"]).resolve() != raiz
                    or not isinstance(anterior["suites"], list)):
                raise ValueError("Relatório final incompatível ou de outro projeto")
            nomes = []
            for item in anterior["suites"]:
                if item["status"] not in ("aprovado", "falhou", "bloqueado"):
                    raise ValueError("Estado de suíte inválido no relatório")
                if item["status"] == "aprovado":
                    continue
                nome = item["nome"]
                atuais = por_nome.get(nome, [])
                if len(atuais) != 1 or any(item[k] != atuais[0][k] for k in ("script", "argumentos", "motor")):
                    raise ValueError(f"Suíte anterior ausente, alterada ou ambígua: {nome}")
                nomes.append(nome)
        except (OSError, KeyError, TypeError) as erro:
            raise ValueError(f"Relatório anterior inválido: {erro}") from erro
    if not nomes:
        raise ValueError("Nenhuma suíte selecionada para executar")
    for nome in nomes:
        if len(por_nome.get(nome, [])) != 1:
            raise ValueError(f"Suíte inexistente ou ambígua: {nome}")
    selecionados = set(nomes)
    return [suite for suite in suites if suite["nome"] in selecionados]


def executar_tentativa(comando, copia, resultados, suite, numero):
    comando = list(comando)
    sufixo = "" if numero == 1 else f"-retry-{numero - 1}"
    base = suite["nome"] + sufixo
    if "--log-file" in comando:
        comando[comando.index("--log-file") + 1] = str(resultados / (base + "-engine.log"))
    log = resultados / (base + ".log")
    execucao = executar_processo(comando, copia, 240, log)
    validacao = validar_saida(execucao["texto"], execucao["codigo"], suite["protocolo"])
    if execucao["timeout"]:
        validacao["status"] = "falhou"
    elif execucao["codigo"] == 2 and "DEPENDÊNCIA INDISPONÍVEL" in execucao["texto"]:
        validacao["status"] = "bloqueado"
    item = {**validacao, "numero": numero, "comando": comando, "log": str(log),
            "timeout": execucao["timeout"], "segundos": execucao["segundos"]}
    # ERROR: FAIL e push_error("FAIL ...") são mensagens de assertions,
    # mas qualquer outro erro do motor torna a tentativa inconclusiva.
    erros_motor = [erro for erro in item["erros"] if not re.match(r"^\s*ERROR: FAIL(?::| )", erro)]
    if item["status"] == "aprovado":
        item["natureza"] = "aprovado"
    elif (item["status"] == "falhou" and not item["timeout"] and not erros_motor
          and item["conclusao_validada"] and item["falhas"] > 0
          and item["codigo_processo"] in (0, 1)):
        item["natureza"] = "verificacao"
    else:
        item["natureza"] = "infraestrutura"
    return item


def executar_regressao(raiz, godot, blender=None, limite_importacao=900, *, nomes=None, reexecutar=None, repeticoes=0):
    """Importa cópia isolada e executa as suítes selecionadas, mesmo após falhas."""
    if type(repeticoes) is not int or not 0 <= repeticoes <= 3:
        raise ValueError("Repetições de diagnóstico devem estar entre 0 e 3")
    raiz = Path(raiz).resolve()
    descobertas = descobrir_testes(raiz)
    suites = selecionar_suites(raiz, descobertas, nomes, reexecutar)
    seletivo = nomes is not None or reexecutar is not None
    identificador = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    resultados = raiz / ".regression/results" / identificador
    resultados.mkdir(parents=True)
    estado = raiz / ".regression/state"
    estado.mkdir(parents=True, exist_ok=True)
    resumo = {"versao": 1, "execucao": identificador, "projeto": str(raiz), "godot": str(godot),
              "suites": [], "problemas": [], "verificacoes": 0, "relatorio": str(resultados / "summary.json")}
    parcial = resultados / "partial.json"
    resumo.update(completo=False, status="em_andamento", codigo=None,
                  escopo="seletivo" if seletivo else "integral",
                  suites_descobertas=len(descobertas), suites_total=len(suites),
                  suites_selecionadas=[suite["nome"] for suite in suites],
                  relatorio_origem=str(Path(reexecutar).resolve()) if reexecutar is not None else None,
                  suite_atual=None, repeticoes_diagnostico=repeticoes)

    def checkpoint(fase, suite_atual=None):
        atualizar_contagens(resumo)
        resumo.update(fase=fase, suite_atual=suite_atual,
                      atualizado_em=datetime.now(timezone.utc).isoformat())
        gravar_json_atomico(parcial, resumo)

    if not suites:
        resumo["problemas"].append({"status": "falhou", "motivo": "Nenhum teste executável encontrado"})
    checkpoint("versao")
    versao = executar_processo([str(godot), "--version"], raiz, 15, resultados / "godot-version.log")
    disponivel = versao["codigo"] == 0 and bool(re.search(r"^4\.\d+", versao["texto"]))
    resumo["motor_versao"] = versao["texto"].strip()
    if not disponivel:
        resumo["problemas"].append({"status": "bloqueado", "motivo": "Executável Godot 4 indisponível ou inválido"})
        resumo["suites"] = [{**suite, "status": "bloqueado", "verificacoes": 0} for suite in suites]
    else:
        checkpoint("copia")
        with tempfile.TemporaryDirectory(prefix="copia-", dir=estado) as temporario:
            copia = preparar_copia(raiz, Path(temporario) / "projeto")
            checkpoint("importacao")
            importacao = executar_processo([str(godot), "--headless", "--path", str(copia), "--editor", "--import",
                                          "--log-file", str(resultados / "import-engine.log")], copia, limite_importacao, resultados / "import.log")
            erros_importacao = re.findall(r"(?mi)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:).*$", importacao["texto"])
            importacao_ok = importacao["codigo"] == 0 and not importacao["timeout"] and not erros_importacao
            resumo["importacao"] = {
                "status": "aprovado" if importacao_ok else "falhou",
                "codigo_processo": importacao["codigo"], "timeout": importacao["timeout"],
                "segundos": importacao["segundos"], "erros": erros_importacao,
                "log": str(resultados / "import.log"),
            }
            if not importacao_ok:
                resumo["problemas"].append({"status": "falhou", "motivo": "Importação Godot falhou", "erros": erros_importacao})
            checkpoint("suites")
            for suite in suites:
                checkpoint("suites", suite)
                if suite["motor"] == "godot" and not importacao_ok:
                    resumo["suites"].append({**suite, "status": "bloqueado", "verificacoes": 0,
                                             "motivo": "Importação Godot falhou; consulte import.log"})
                    checkpoint("suites")
                    print(suite["nome"] + ": bloqueado; importação inválida", flush=True)
                    continue
                if suite["motor"] == "blender":
                    executavel = blender or os.environ.get("BLENDER_EXE") or shutil.which("blender")
                    if not executavel or not Path(executavel).is_file():
                        resumo["suites"].append({**suite, "status": "bloqueado", "verificacoes": 0,
                                                 "motivo": "Blender/bpy indisponível; configure BLENDER_EXE"})
                        checkpoint("suites")
                        print(suite["nome"] + ": bloqueado; Blender/bpy indisponível", flush=True)
                        continue
                    comando = comando_blender(executavel, suite["script"])
                else:
                    comando = [str(godot), "--path", str(copia), "--fixed-fps", "60", "--audio-driver", "Dummy"]
                    if not suite["grafico"]:
                        comando.append("--headless")
                    comando += ["--script", "res://" + suite["script"], "--log-file", str(resultados / (suite["nome"] + "-engine.log"))]
                    if suite["argumentos"]:
                        comando += ["--", *suite["argumentos"]]
                primeira = executar_tentativa(comando, copia, resultados, suite, 1)
                tentativas = [primeira]
                diagnostico = primeira["natureza"]
                if diagnostico == "verificacao":
                    diagnostico = "nao_repetido"
                    for numero in range(2, repeticoes + 2):
                        checkpoint("suites", {**suite, "tentativas": tentativas, "tentativa_atual": numero})
                        tentativa = executar_tentativa(comando, copia, resultados, suite, numero)
                        tentativas.append(tentativa)
                        if tentativa["natureza"] == "aprovado":
                            diagnostico = "intermitente"
                            break
                        if tentativa["natureza"] != "verificacao":
                            diagnostico = "inconclusivo"
                            break
                        diagnostico = "persistente"
                # O resultado principal e as contagens continuam sendo os da
                # primeira tentativa, mesmo quando uma repetição passa.
                item = {**suite, **primeira, "tentativas": tentativas, "diagnostico": diagnostico}
                resumo["suites"].append(item)
                checkpoint("suites")
                print(f'{suite["nome"]}: {item["status"]}; {item["verificacoes"]} verificações; {item["falhas"]} falhas; diagnóstico={diagnostico}', flush=True)
            checkpoint("artefatos")
            artefatos = copia / "output/validation"
            if any(artefatos.iterdir()):
                shutil.copytree(artefatos, resultados / "artefatos")
    atualizar_contagens(resumo)
    estados = [item["status"] for item in resumo["suites"] + resumo["problemas"]]
    codigo = 1 if "falhou" in estados or not suites else 2 if "bloqueado" in estados else 0
    resumo["codigo"] = codigo
    resumo["status"] = {0: "aprovado", 1: "falhou", 2: "bloqueado"}[codigo]
    resumo.update(completo=True, fase="finalizado", suite_atual=None,
                  atualizado_em=datetime.now(timezone.utc).isoformat())
    gravar_json_atomico(resultados / "summary.json", resumo)
    parcial.unlink(missing_ok=True)
    print(f'REGRESSÃO ({resumo["escopo"]}): {resumo["status"]}; relatório: {resumo["relatorio"]}', flush=True)
    return codigo, resumo


def preparar_copia(origem, destino):
    """Copia recursos de execução; nunca reaproveita relatórios antigos."""
    destino.mkdir(parents=True, exist_ok=True)
    for nome in ("assets", "cenas", "codigo", "dados", "ferramentas", "testes", "tests", "tools"):
        if (origem / nome).is_dir():
            shutil.copytree(origem / nome, destino / nome,
                            ignore=shutil.ignore_patterns("*.blend", "*.blend1", "*.blend.import", "__pycache__"))
    for nome in ("project.godot", "icon.svg", "icon.svg.import"):
        if (origem / nome).is_file():
            shutil.copy2(origem / nome, destino / nome)
    (destino / "output/validation").mkdir(parents=True)
    return destino


def executar_processo(comando, cwd, limite, log):
    """Captura stdout/stderr juntos; mata somente a árvore filha no timeout."""
    inicio = time.monotonic()
    resultado = {"codigo": 1, "timeout": False, "comando": list(comando)}
    with Path(log).open("w", encoding="utf-8") as arquivo:
        try:
            processo = subprocess.Popen(comando, cwd=cwd, stdout=arquivo, stderr=subprocess.STDOUT,
                                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            try:
                resultado["codigo"] = processo.wait(timeout=limite)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(processo.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                processo.kill()
                processo.wait(timeout=10)
                resultado["timeout"] = True
                arquivo.write("\nTEMPO ESGOTADO: processo encerrado pelo runner.\n")
        except OSError as erro:
            resultado["codigo"] = 2
            arquivo.write(f"DEPENDÊNCIA INDISPONÍVEL: {erro}\n")
    resultado["texto"] = Path(log).read_text(encoding="utf-8", errors="replace")
    resultado["segundos"] = round(time.monotonic() - inicio, 3)
    return resultado


def validar_saida(texto, codigo, protocolo):
    """Exige conclusão explícita, contagem consistente e ausência de erros."""
    aprovadas = re.findall(r"(?m)^PASS(?::| )\s*(.*)$", texto)
    reprovadas = re.findall(r"(?m)^(?:ERROR: )?FAIL(?::| )\s*(.*)$", texto)
    erros = re.findall(r"(?mi)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:|Traceback \(most recent call last\)).*$", texto)
    quantidade = len(aprovadas) + len(reprovadas)
    falhas = len(reprovadas)
    concluido = False
    if protocolo == "checks":
        marcadores = re.findall(r"(?m)^[A-Z ]*CHECKS: (\d+) \| FAILURES: (\d+)\s*$", texto)
        if len(marcadores) == 1:
            declarado, falhas_declaradas = map(int, marcadores[0])
            concluido = declarado == quantidade and falhas_declaradas == falhas
    elif protocolo == "json":
        marcadores = re.findall(r"(?m)^(ANIMATION )?RESULT (\{[^\n]*\})\s*$", texto)
        if len(marcadores) == 1:
            animacao, marcador = marcadores[0]
            try:
                dados = json.loads(marcador)
                falhas_json = dados["failed"]
                concluido = isinstance(falhas_json, list) and falhas_json == reprovadas
                if "passed" in dados:
                    concluido = concluido and dados["passed"] == aprovadas
                else:
                    concluido = concluido and bool(animacao)
                # Uma declaração inválida nunca apaga falhas já observadas no log.
                if isinstance(falhas_json, list):
                    falhas = max(falhas, len(falhas_json))
                    if concluido:
                        reprovadas = falhas_json
            except (ValueError, KeyError, TypeError):
                concluido = False
    elif protocolo == "masonry":
        quantidade = len(re.findall(r"(?m)^GODOT GLB READY: .+ \| meshes=[1-9]\d*\s*$", texto))
        marcadores = re.findall(r"(?m)^GODOT MASONRY IMPORT FAILURES: (\d+)\s*$", texto)
        if len(marcadores) == 1:
            falhas = int(marcadores[0])
            concluido = True
    elif protocolo == "cement":
        marcadores = re.findall(r"(?m)^CEMENT SACK GODOT: meshes=(\d+) \| failures=(\d+)\s*$", texto)
        if len(marcadores) == 1:
            malhas, falhas = map(int, marcadores[0])
            quantidade = 1 if malhas >= 3 else 0
            concluido = True
    elif protocolo == "unittest":
        marcadores = re.findall(r"Ran (\d+) tests? in", texto)
        quantidade = int(marcadores[-1]) if marcadores else 0
        concluido = bool(marcadores) and bool(re.search(r"(?m)^OK\s*$", texto))
    valido = concluido and quantidade > 0 and falhas == 0 and codigo == 0 and not erros
    return {"status": "aprovado" if valido else "falhou", "verificacoes": quantidade,
            "falhas": falhas, "reprovadas": reprovadas, "erros": erros,
            "conclusao_validada": concluido, "codigo_processo": codigo}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Executa regressões reais sem alterar o projeto original.")
    parser.add_argument("--godot", default=os.environ.get("GODOT_EXE") or os.environ.get("GODOT_BIN") or "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe")
    parser.add_argument("--blender", default=os.environ.get("BLENDER_EXE"))
    parser.add_argument("--import-timeout", type=int, default=900, help="Limite finito da importação fria em segundos (padrão: 900).")
    parser.add_argument("--diagnose-retries", type=int, choices=range(4), default=0,
                        help="Até 3 repetições diagnósticas de falhas de verificações; nunca altera a reprovação original.")
    selecao = parser.add_mutually_exclusive_group()
    selecao.add_argument("--suite", action="append", help="Nome exato da suíte; repita para selecionar várias.")
    selecao.add_argument("--rerun-failed", type=Path, help="Reexecuta suítes falhas ou bloqueadas de um summary.json final do mesmo projeto.")
    selecao.add_argument("--list-suites", action="store_true", help="Lista suítes descobertas sem importar nem executar.")
    argumentos = parser.parse_args()
    if argumentos.import_timeout <= 0:
        parser.error("--import-timeout deve ser positivo")
    raiz = Path(__file__).resolve().parents[1]
    if argumentos.list_suites:
        suites = descobrir_testes(raiz)
        for suite in suites:
            print(f'{suite["nome"]} | {suite["script"]} | {suite["motor"]} {" ".join(suite["argumentos"])}')
        print(f"Total: {len(suites)}")
        raise SystemExit(0 if suites else 1)
    try:
        codigo, _ = executar_regressao(raiz, argumentos.godot, argumentos.blender, argumentos.import_timeout,
                                       nomes=argumentos.suite, reexecutar=argumentos.rerun_failed,
                                       repeticoes=argumentos.diagnose_retries)
    except ValueError as erro:
        parser.error(str(erro))
    raise SystemExit(codigo)

