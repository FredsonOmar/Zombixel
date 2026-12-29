"""Regressão local Godot: códigos 0 aprovado, 1 falhou, 2 bloqueado."""
import json
import math
from statistics import median
import re
import os
from pathlib import Path, PurePosixPath
import subprocess
import time
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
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
                       "grafico": caminho.stem in ("prototype_checks", "voxel_crowd_batch_checks"), "argumentos": [],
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


def tempo_valido(valor):
    return type(valor) in (int, float) and math.isfinite(valor) and valor >= 0


def resumir_telemetria(resumo):
    """Máximo individual e soma de CPU; nunca soma picos como RAM simultânea."""
    def agregar(itens):
        excluidos = sum(t.get("escopo") == "launcher_console" for t in itens)
        itens = [t for t in itens if t.get("escopo", "processo_principal") == "processo_principal"]
        ram = [t["pico_ram_bytes"] for t in itens if tempo_valido(t.get("pico_ram_bytes"))]
        cpu = [t["cpu_segundos"] for t in itens if tempo_valido(t.get("cpu_segundos"))]
        return {"launchers_excluidos": excluidos, "medidos": sum(t.get("status") == "disponivel" for t in itens),
                "medidos_ram": len(ram), "medidos_cpu": len(cpu),
                "pico_ram_bytes": max(ram) if ram else None,
                "cpu_segundos": round(sum(cpu), 6) if cpu else None}
    suites = resumo["suites"]
    primeiras = [s.get("telemetria") or {} for s in suites]
    extras = [t.get("telemetria") or {} for s in suites for t in s.get("tentativas", [])[1:]]
    importacao = resumo.get("importacao") or {}
    imports = ([((s.get("importacao") or {}).get("telemetria") or {}) for s in suites]
               if importacao.get("modo") == "por_suite" or modo_execucao(resumo)[0] == "copia_por_suite"
               else [importacao.get("telemetria") or {}])
    return {"escopo": "processo_principal", "suites": agregar(primeiras),
            "repeticoes": agregar(extras), "importacoes": agregar(imports)}


def resumir_gargalos(resumo):
    """Resume decisões do escalonador, não mede saturação contínua dos recursos."""
    paralelo = resumo.get("paralelismo") or {}
    if not paralelo.get("adaptativo"):
        return {"status": "nao_aplicavel"}
    lotes = paralelo.get("lotes")
    if not isinstance(lotes, list):
        return {"status": "indisponivel", "motivo": "Decisoes de lote ausentes ou invalidas"}
    if not lotes:
        return {"status": "sem_decisoes"}
    recursos = ("ram", "cpu", "disco")
    contagens = dict.fromkeys(recursos, 0)
    ausentes = dict.fromkeys(recursos, 0)
    limitacoes_sem_telemetria = dict.fromkeys(recursos, 0)
    reduzidas = bloqueadas = livres = empates = 0
    for lote in lotes:
        limites = lote.get("limites") if isinstance(lote, dict) else None
        amostra = lote.get("amostra") if isinstance(lote, dict) else None
        if (not isinstance(limites, dict) or not isinstance(amostra, dict)
                or any(type(limites.get(k)) is not int or limites[k] < 0
                       for k in (*recursos, "solicitado"))
                or not 1 <= limites["solicitado"] <= 4
                or type(lote.get("jobs")) is not int
                or lote["jobs"] != min(limites[k] for k in (*recursos, "solicitado"))):
            return {"status": "indisponivel", "motivo": "Decisao de lote incompleta ou inconsistente"}
        jobs = lote["jobs"]
        ram, disco = amostra.get("ram_livre"), amostra.get("disco_livre")
        cpus, carga = amostra.get("cpu_logicas"), amostra.get("cpu_ocupacao")
        sem_medicao = {"ram": type(ram) is not int or ram < 0,
                       "disco": type(disco) is not int or disco < 0,
                       "cpu": not (type(cpus) is int and cpus > 0 and tempo_valido(carga) and carga <= 1)}
        for k in recursos:
            ausentes[k] += int(sem_medicao[k])
        if jobs == limites["solicitado"]:
            livres += 1
            continue
        if jobs == 0:
            bloqueadas += 1
        else:
            reduzidas += 1
        limitantes = [k for k in recursos if limites[k] == jobs]
        for k in limitantes:
            contagens[k] += 1
            limitacoes_sem_telemetria[k] += int(sem_medicao[k])
        empates += int(len(limitantes) > 1)
    maior = max(contagens.values())
    return {"status": "disponivel", "decisoes": len(lotes), "reduzidas": reduzidas,
            "bloqueadas": bloqueadas, "sem_restricao": livres, "empates": empates,
            "limitacoes_por_recurso": contagens, "sem_telemetria": ausentes,
            "limitacoes_sem_telemetria": limitacoes_sem_telemetria,
            "predominantes": [k for k in recursos if maior and contagens[k] == maior]}


def recomendar_recursos(resumo, gargalos):
    """Sugestoes observacionais; nunca muda a configuracao do executor."""
    if gargalos["status"] != "disponivel":
        return {"status": gargalos["status"], "jobs_candidato": None, "acoes": []}
    paralelo = resumo["paralelismo"]
    config = paralelo.get("config_recursos")
    campos = ("ram_reserva_mib", "ram_por_job_mib", "disco_reserva_mib")
    if (not isinstance(config, dict)
            or any(type(config.get(k)) is not int or not 1 <= config[k] <= 1048576 for k in campos)):
        return {"status": "indisponivel", "jobs_candidato": None, "acoes": [],
                "motivo": "Configuracao de recursos ausente ou invalida"}
    acoes = []
    if any(gargalos["sem_telemetria"].values()):
        acoes.append("verificar_telemetria")
    for recurso, acao in (("ram", "liberar_ram"), ("cpu", "reduzir_carga_cpu"),
                          ("disco", "liberar_disco")):
        if gargalos["limitacoes_por_recurso"][recurso] > gargalos["limitacoes_sem_telemetria"][recurso]:
            acoes.append(acao)
    final = resumo.get("completo") is True
    candidato = None
    solicitado = paralelo.get("solicitados")
    lotes = paralelo["lotes"]
    motivo = "evidencia_insuficiente"
    if not final:
        motivo = "relatorio_parcial"
    elif gargalos["bloqueadas"]:
        motivo = "decisao_bloqueada"
    elif any(p.get("status") == "bloqueado" for p in resumo.get("problemas", [])):
        motivo = "bloqueio_execucao"
    elif any(gargalos["sem_telemetria"].values()):
        motivo = "telemetria_incompleta"
    elif type(solicitado) is int and 2 <= solicitado <= 4:
        # A cauda da fila nao demonstra restricao de capacidade.
        completos = [l for l in lotes if l["limites"]["solicitado"] == solicitado]
        maior = max(l["jobs"] for l in lotes)
        if len(completos) >= 2 and all(l["jobs"] < solicitado for l in completos):
            if 2 <= maior < solicitado:
                candidato = maior
                motivo = "restricao_repetida"
                acoes.append("experimentar_menos_jobs")
            elif maior == 1:
                motivo = "apenas_um_job_observado"
                acoes.append("avaliar_modo_sequencial")
    return {"status": "disponivel" if final else "provisorio",
            "jobs_candidato": candidato, "motivo_jobs": motivo,
            "config_recursos_preservada": {k: config[k] for k in campos}, "acoes": acoes}


def resumir_desempenho(resumo):
    """Tempos de processo, não FPS; repetições ficam fora da medição principal."""
    medidos = [{"nome": item["nome"], "segundos": item["segundos"],
                "status": item.get("status")} for item in resumo["suites"]
               if tempo_valido(item.get("segundos"))]
    medidos.sort(key=lambda item: (-item["segundos"], item["nome"]))
    extras = [t["segundos"] for item in resumo["suites"]
              for t in item.get("tentativas", [])[1:] if tempo_valido(t.get("segundos"))]
    importacao = resumo.get("importacao", {}).get("segundos")
    gargalos = resumir_gargalos(resumo)
    return {"suites_medidas": len(medidos), "segundos_suites": round(sum(i["segundos"] for i in medidos), 3),
            "segundos_repeticoes": round(sum(extras), 3),
            "segundos_importacao": importacao if tempo_valido(importacao) else None,
            "segundos_copia": resumo.get("segundos_copia"),
            "mais_lentas": medidos[:10], "telemetria": resumir_telemetria(resumo),
            "gargalos_recursos": gargalos,
            "recomendacoes_recursos": recomendar_recursos(resumo, gargalos)}


def modo_execucao(relatorio):
    paralelo = relatorio.get("paralelismo", {})
    if not isinstance(paralelo, dict) or type(paralelo.get("adaptativo", False)) is not bool:
        raise ValueError("Paralelismo invalido no relatorio")
    assinatura = None
    if paralelo.get("adaptativo"):
        lotes = paralelo.get("lotes")
        if not isinstance(lotes, list) or any(
                not isinstance(lote, dict) or type(lote.get("jobs")) is not int for lote in lotes):
            raise ValueError("Lotes adaptativos invalidos ou sem quantidade de jobs")
        assinatura = (paralelo.get("config_recursos"), [lote["jobs"] for lote in lotes],
                      "aprendizado_ram" in paralelo)
    return paralelo.get("modo", "sequencial"), paralelo.get("jobs", 1), assinatura


def comparar_desempenho(base, atual, percentual=20.0, minimo_segundos=1.0):
    """Compara primeiras tentativas aprovadas e equivalentes de dois relatórios finais."""
    if not tempo_valido(percentual) or percentual <= 0 or not tempo_valido(minimo_segundos):
        raise ValueError("Limiares inválidos")
    def indexar(relatorio):
        if (not isinstance(relatorio, dict) or relatorio.get("versao") != 1 or relatorio.get("completo", True) is not True
                or relatorio.get("codigo") not in (0, 1, 2)
                or relatorio.get("status") != {0: "aprovado", 1: "falhou", 2: "bloqueado"}[relatorio["codigo"]]
                or not isinstance(relatorio.get("suites"), list)
                or not relatorio.get("projeto") or not relatorio.get("motor_versao")):
            raise ValueError("Relatório final inválido ou sem identificação do motor")
        indice = {}
        for item in relatorio["suites"]:
            if not isinstance(item, dict) or not isinstance(item.get("nome"), str) or not item["nome"]:
                raise ValueError("Identidade de suíte inválida")
            nome = item["nome"]
            if nome in indice:
                raise ValueError(f"Nome de suíte ambíguo: {nome}")
            indice[nome] = item
        return indice
    anteriores, recentes = indexar(base), indexar(atual)
    if modo_execucao(base) != modo_execucao(atual):
        raise ValueError("Modos de execução ou concorrência diferentes")
    if Path(base["projeto"]).resolve() != Path(atual["projeto"]).resolve():
        raise ValueError("Relatórios de projetos/worktrees diferentes")
    if base["motor_versao"] != atual["motor_versao"] or not re.match(r"^4\.\d+", base["motor_versao"]):
        raise ValueError("Versões Godot diferentes ou indisponíveis")
    resultado = {"percentual_limite": percentual, "minimo_segundos": minimo_segundos,
                 "comparaveis": 0, "mais_lentas": 0, "mais_rapidas": 0, "estaveis": 0,
                 "suites": [], "nao_comparaveis": []}
    campos = ("script", "motor", "argumentos", "protocolo", "grafico", "verificacoes")
    for nome in sorted(anteriores.keys() | recentes.keys()):
        a, b = anteriores.get(nome), recentes.get(nome)
        motivo = None
        if a is None or b is None:
            motivo = "ausente_em_um_relatorio"
        elif any(c not in a or c not in b or a[c] != b[c] for c in campos):
            motivo = "identidade_ou_contagem_diferente"
        elif a["motor"] != "godot":
            motivo = "motor_sem_versao_comparavel"
        elif any(i.get("status") != "aprovado" or i.get("timeout") is not False
                 or type(i["verificacoes"]) is not int or i["verificacoes"] <= 0 for i in (a, b)):
            motivo = "resultado_nao_aprovado"
        elif any(not tempo_valido(i.get("segundos")) or i["segundos"] <= 0 for i in (a, b)):
            motivo = "tempo_invalido"
        if motivo:
            resultado["nao_comparaveis"].append({"nome": nome, "motivo": motivo})
            continue
        delta = b["segundos"] - a["segundos"]
        variacao = 100 * delta / a["segundos"]
        relevante = abs(delta) >= minimo_segundos and abs(variacao) >= percentual
        classe = ("mais_lenta" if delta > 0 else "mais_rapida") if relevante else "estavel"
        resultado[{"mais_lenta": "mais_lentas", "mais_rapida": "mais_rapidas", "estavel": "estaveis"}[classe]] += 1
        resultado["suites"].append({"nome": nome, "segundos_base": a["segundos"], "segundos_atual": b["segundos"],
                                    "delta_segundos": round(delta, 3), "variacao_percentual": round(variacao, 2),
                                    "classificacao": classe})
    resultado["comparaveis"] = len(resultado["suites"])
    resultado["suites"].sort(key=lambda i: (-i["delta_segundos"], i["nome"]))
    return resultado


def comparar_eficiencia(base, atual):
    """Compara custo total observado entre modos, sem atribuir causalidade."""
    def medir(rel):
        if consolidar_qualidade(rel)["resultado"] != "aprovado":
            raise ValueError("Eficiencia exige duas rodadas finais aprovadas")
        git = rel.get("git") or {}
        if (not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(git.get("commit")))
                or git.get("sujo") is not False or git.get("sparse") is not False
                or git.get("estavel") is not True):
            raise ValueError("Revisao Git nao atestada ou checkout parcial")
        if not isinstance(rel.get("execucao"), str) or not rel["execucao"]:
            raise ValueError("Identificador de execucao ausente")
        if not isinstance(rel.get("godot"), str) or not rel["godot"] or not re.match(r"^4\.\d+", str(rel.get("motor_versao"))):
            raise ValueError("Motor Godot nao identificado")
        modo, jobs, _ = modo_execucao(rel)
        if (type(jobs) is not int or not 1 <= jobs <= 4
                or modo not in ("sequencial", "copia_por_suite")
                or (modo == "sequencial" and jobs != 1)):
            raise ValueError("Modo de execucao invalido")
        campos = ("nome", "script", "motor", "argumentos", "protocolo", "grafico", "tipo", "verificacoes")
        identidades = []
        for suite in rel["suites"]:
            if (any(k not in suite for k in campos) or suite["motor"] != "godot"
                    or suite["grafico"] is not False or suite.get("timeout") is not False
                    or len(suite.get("tentativas", [])) > 1
                    or not tempo_valido(suite.get("segundos")) or suite["segundos"] <= 0):
                raise ValueError("Suite sem medicao headless aprovada e comparavel")
            identidades.append([suite[k] for k in campos])
        imp = rel.get("importacao") or {}
        copia = rel.get("copia") or {}
        quantidade = len(identidades) if modo == "copia_por_suite" else 1
        if (imp.get("status") != "aprovado" or imp.get("timeout") is not False
                or copia.get("status") != "aprovado"
                or (modo == "copia_por_suite" and (imp.get("modo") != "por_suite"
                    or type(imp.get("importacoes")) is not int or imp["importacoes"] != quantidade))
                or (modo == "sequencial" and imp.get("modo") == "por_suite")):
            raise ValueError("Copia ou importacao incompleta ou incompativel")
        tempos = {"parede": rel.get("segundos_rodada"), "copia": rel.get("segundos_copia"),
                  "importacao": imp.get("segundos"), "suites": sum(s["segundos"] for s in rel["suites"])}
        if any(not tempo_valido(v) for v in tempos.values()) or tempos["parede"] <= 0:
            raise ValueError("Tempos de execucao ausentes ou invalidos")
        return identidades, quantidade, tempos
    ids_a, imports_a, a = medir(base)
    ids_b, imports_b, b = medir(atual)
    if (base["execucao"] == atual["execucao"] or base["git"]["commit"] != atual["git"]["commit"]
            or Path(base["projeto"]).resolve() != Path(atual["projeto"]).resolve()
            or Path(base["godot"]).resolve() != Path(atual["godot"]).resolve()
            or base["motor_versao"] != atual["motor_versao"]
            or base["escopo"] != atual["escopo"] or base["suites_descobertas"] != atual["suites_descobertas"]
            or ids_a != ids_b):
        raise ValueError("Execucoes, revisao, motor ou plano de suites incompativeis")
    if modo_execucao(base)[0] == modo_execucao(atual)[0] == "sequencial":
        raise ValueError("Comparacao de paralelismo exige ao menos uma rodada paralela")
    def diferenca(chave):
        delta = b[chave] - a[chave]
        return {"segundos_base": a[chave], "segundos_atual": b[chave],
                "delta_segundos": round(delta, 3),
                "variacao_percentual": round(100 * delta / a[chave], 2) if a[chave] else None}
    return {"execucao_base": base["execucao"], "execucao_atual": atual["execucao"],
            "commit": base["git"]["commit"], "suites_comparadas": len(ids_a),
            "observacional": True,
            "paralelismo_base": base.get("paralelismo"), "paralelismo_atual": atual.get("paralelismo"),
            "tempo_parede": {**diferenca("parede"), "aceleracao": round(a["parede"] / b["parede"], 4)},
            "copia": diferenca("copia"), "suites": diferenca("suites"),
            "importacao": {**diferenca("importacao"), "quantidade_base": imports_a, "quantidade_atual": imports_b}}


def resumir_concorrencia_benchmark(rel):
    """Valida lotes aprovados; largura planejada nao mede simultaneidade real."""
    p = rel.get("paralelismo") or {}
    modo, jobs, _ = modo_execucao(rel)
    total = len(rel["suites"])
    solicitado = p.get("solicitados", jobs)
    if (type(solicitado) is not int or not 1 <= solicitado <= 4
            or jobs != min(solicitado, total)
            or (modo == "sequencial" and solicitado != 1)):
        raise ValueError("Concorrencia solicitada inconsistente")
    larguras = []
    if p.get("adaptativo"):
        if (modo != "copia_por_suite" or solicitado < 2
                or not isinstance(p.get("lotes"), list) or p.get("em_andamento", []) != []):
            raise ValueError("Plano adaptativo incompleto")
        inicio = 0
        for lote in p["lotes"]:
            maximo = min(jobs, total - inicio)
            if (not isinstance(lote, dict) or type(lote.get("inicio")) is not int
                    or lote["inicio"] != inicio or type(lote.get("jobs")) is not int
                    or not 1 <= lote["jobs"] <= maximo):
                raise ValueError("Lote adaptativo fora do plano")
            limites = lote.get("limites")
            if (not isinstance(limites, dict)
                    or any(type(limites.get(k)) is not int or limites[k] < 0
                           for k in ("ram", "cpu", "disco", "solicitado"))
                    or limites["solicitado"] != maximo
                    or min(limites[k] for k in ("ram", "cpu", "disco", "solicitado")) != lote["jobs"]):
                raise ValueError("Limites de lote adaptativo inconsistentes")
            larguras.append(lote["jobs"])
            inicio += lote["jobs"]
        if inicio != total:
            raise ValueError("Lotes adaptativos nao cobrem todas as suites")
        origem = "lotes_registrados"
    else:
        larguras = [min(jobs, total - inicio) for inicio in range(0, total, jobs)]
        origem = "plano_inferido"
    return {"execucao": rel["execucao"], "origem": origem, "larguras_planejadas": larguras,
            "lotes": len(larguras), "largura_maxima": max(larguras),
            "largura_media": round(total / len(larguras), 3)}


def resumir_gargalos_benchmark(rodadas):
    """Agrega decisoes observadas, sem tratar dados ausentes como ausencia de gargalo."""
    diagnosticos = [(r["execucao"], resumir_gargalos(r)) for r in rodadas]
    aplicaveis = [(nome, d) for nome, d in diagnosticos if d["status"] != "nao_aplicavel"]
    if not aplicaveis:
        return {"status": "nao_aplicavel", "rodadas": len(rodadas)}
    validos = [d for _, d in aplicaveis if d["status"] == "disponivel"]
    ausentes = [{"execucao": nome, "status": d["status"]}
                for nome, d in aplicaveis if d["status"] != "disponivel"]
    resultado = {"status": ("disponivel" if not ausentes else "parcial" if validos else "indisponivel"),
                 "rodadas": len(rodadas), "rodadas_com_diagnostico": len(validos),
                 "rodadas_sem_diagnostico": len(ausentes), "sem_diagnostico": ausentes}
    if not validos:
        return resultado
    for chave in ("decisoes", "reduzidas", "bloqueadas", "sem_restricao", "empates"):
        resultado[chave] = sum(d[chave] for d in validos)
    recursos = ("ram", "cpu", "disco")
    for chave in ("limitacoes_por_recurso", "sem_telemetria", "limitacoes_sem_telemetria"):
        resultado[chave] = {k: sum(d[chave][k] for d in validos) for k in recursos}
    restritas = resultado["reduzidas"] + resultado["bloqueadas"]
    contagens = resultado["limitacoes_por_recurso"]
    maior = max(contagens.values())
    resultado.update(rodadas_com_restricao=sum(d["reduzidas"] + d["bloqueadas"] > 0 for d in validos),
                     percentual_decisoes_restritas=round(100 * restritas / resultado["decisoes"], 2),
                     predominantes=[k for k in recursos if maior and contagens[k] == maior])
    return resultado


def comparar_benchmarks(base, atual):
    """Compara series independentes de rodadas, sem inferencia estatistica."""
    if any(not isinstance(grupo, list) or len(grupo) < 3 for grupo in (base, atual)):
        raise ValueError("Benchmark exige pelo menos tres rodadas em cada serie")
    ids = [r.get("execucao") if isinstance(r, dict) else None for r in base + atual]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Identificadores de benchmark ausentes ou duplicados")

    def politica(rel):
        p = rel.get("paralelismo") or {}
        modo, jobs, _ = modo_execucao(rel)
        return {"modo": modo, "jobs": jobs, "solicitados": p.get("solicitados", jobs),
                "adaptativo": bool(p.get("adaptativo")),
                "config_recursos": p.get("config_recursos"),
                "aprendizado_ram": "aprendizado_ram" in p,
                "calibracao_ram": p.get("calibracao_ram")}

    politicas = [politica(grupo[0]) for grupo in (base, atual)]
    for grupo, assinatura in zip((base, atual), politicas):
        if any(politica(r) != assinatura for r in grupo):
            raise ValueError("Politicas de paralelismo diferentes dentro da serie")
    # Cada amostra precisa satisfazer o contrato do comparador de duas rodadas.
    # Uma ancora da serie oposta permite validar tambem uma serie sequencial.
    comparacoes_base = [comparar_eficiencia(r, atual[0]) for r in base]
    comparacoes_atual = [comparar_eficiencia(base[0], r) for r in atual]

    def estatisticas(valores):
        m = median(valores)
        return {"amostras": len(valores), "valores_segundos": valores,
                "mediana": round(m, 3), "minimo": min(valores), "maximo": max(valores),
                "amplitude": round(max(valores) - min(valores), 3),
                "mad": round(median(abs(v - m) for v in valores), 3)}

    resultado = {"observacional": True, "commit": base[0]["git"]["commit"],
                 "suites_comparadas": comparacoes_base[0]["suites_comparadas"],
                 "execucoes_base": ids[:len(base)], "execucoes_atual": ids[len(base):],
                 "politica_base": politicas[0], "politica_atual": politicas[1],
                 "gargalos": {"base": resumir_gargalos_benchmark(base),
                              "atual": resumir_gargalos_benchmark(atual)},
                 "concorrencia": {"base": [resumir_concorrencia_benchmark(r) for r in base],
                                  "atual": [resumir_concorrencia_benchmark(r) for r in atual]}}
    for chave in ("tempo_parede", "copia", "importacao", "suites"):
        a = [c[chave]["segundos_base"] for c in comparacoes_base]
        b = [c[chave]["segundos_atual"] for c in comparacoes_atual]
        ma, mb = median(a), median(b)
        classe = ("atual_menor_sem_sobreposicao" if max(b) < min(a)
                  else "atual_maior_sem_sobreposicao" if min(b) > max(a)
                  else "intervalos_sobrepostos")
        resultado[chave] = {"base": estatisticas(a), "atual": estatisticas(b),
                            "delta_mediana_segundos": round(mb - ma, 3),
                            "variacao_mediana_percentual": round(100 * (mb - ma) / ma, 2) if ma else None,
                            "classificacao": classe}
        if chave == "tempo_parede":
            resultado[chave]["aceleracao_mediana"] = round(ma / mb, 4)
    return resultado


def git_leitura(raiz, *argumentos):
    """Git somente leitura, sem atualização opcional do índice."""
    saida = subprocess.run(["git", "--no-optional-locks", "-C", str(raiz), *argumentos],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=20, check=True).stdout
    return saida if "-z" in argumentos else saida.strip()


def registrar_git(raiz):
    """Não atribui a um commit arquivos de fixtures dentro de outro repositório."""
    indisponivel = {"commit": None, "sujo": None, "sparse": None}
    try:
        if Path(git_leitura(raiz, "rev-parse", "--show-toplevel")).resolve() != Path(raiz).resolve():
            return indisponivel
        commit = git_leitura(raiz, "rev-parse", "HEAD")
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
            return indisponivel
        sujo = bool(git_leitura(raiz, "status", "--porcelain=v1", "--untracked-files=normal"))
        try:
            sparse = git_leitura(raiz, "config", "--bool", "--get", "core.sparseCheckout") == "true"
        except subprocess.CalledProcessError as erro:
            if erro.returncode != 1:
                raise
            sparse = False
        return {"commit": commit, "sujo": sujo, "sparse": sparse}
    except (OSError, subprocess.SubprocessError):
        return indisponivel


def comparar_revisoes(base, atual):
    """Compara resultados observados; não atribui causalidade a arquivos alterados."""
    def indexar(relatorio):
        if (not isinstance(relatorio, dict) or relatorio.get("versao") != 1
                or relatorio.get("completo") is not True or relatorio.get("escopo") != "integral"
                or relatorio.get("codigo") not in (0, 1, 2)
                or relatorio.get("status") != {0: "aprovado", 1: "falhou", 2: "bloqueado"}[relatorio["codigo"]]
                or not isinstance(relatorio.get("suites"), list)
                or not relatorio.get("projeto") or not isinstance(relatorio.get("git"), dict)):
            raise ValueError("Comparação exige relatórios finais integrais com revisão Git")
        git = relatorio["git"]
        if (not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(git.get("commit")))
                or git.get("sujo") is not False or git.get("estavel") is not True
                or git.get("sparse") is not False):
            raise ValueError("Revisão ausente, modificada, instável ou checkout parcial")
        indice = {}
        for item in relatorio["suites"]:
            if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                    or not item["nome"] or item["nome"] in indice
                    or item.get("status") not in ("aprovado", "falhou", "bloqueado")
                    or type(item.get("verificacoes")) is not int or item["verificacoes"] < 0):
                raise ValueError("Suíte inválida ou ambígua")
            indice[item["nome"]] = item
        if not indice:
            raise ValueError("Nenhuma suíte registrada")
        if "suites_total" in relatorio and relatorio["suites_total"] != len(indice):
            raise ValueError("Contagem de suítes incompatível")
        return indice

    anteriores, recentes = indexar(base), indexar(atual)
    if modo_execucao(base) != modo_execucao(atual):
        raise ValueError("Modos de execução ou concorrência diferentes")
    if Path(base["projeto"]).resolve() != Path(atual["projeto"]).resolve():
        raise ValueError("Relatórios de worktrees diferentes")
    if (base.get("motor_versao") != atual.get("motor_versao")
            or not re.match(r"^4\.\d+", str(base.get("motor_versao")))):
        raise ValueError("Versões Godot diferentes ou indisponíveis")
    resultado = {"commit_base": base["git"]["commit"], "commit_atual": atual["git"]["commit"],
                 "contagens": {}, "suites": [], "mudancas_verificacoes": []}
    campos = ("script", "motor", "argumentos", "protocolo", "grafico", "tipo")

    def estado(item):
        if item["status"] == "aprovado" and item["verificacoes"] > 0:
            return "aprovado"
        if item["status"] == "falhou" and item.get("natureza") == "verificacao":
            return "falhou"
        return "infraestrutura"

    for nome in sorted(anteriores.keys() | recentes.keys()):
        a, b = anteriores.get(nome), recentes.get(nome)
        if a is None:
            classe = "nova_suite"
        elif b is None:
            classe = "suite_ausente"
        elif any(c not in a or c not in b or a[c] != b[c] for c in campos):
            classe = "identidade_alterada"
        elif a["motor"] != "godot":
            classe = "motor_nao_comparavel"
        elif "infraestrutura" in (estado(a), estado(b)):
            classe = "infraestrutura"
        else:
            classe = {("aprovado", "falhou"): "nova_falha", ("falhou", "aprovado"): "corrigida",
                      ("falhou", "falhou"): "falha_persistente", ("aprovado", "aprovado"): "aprovada"}[estado(a), estado(b)]
            if a["verificacoes"] != b["verificacoes"]:
                resultado["mudancas_verificacoes"].append({"nome": nome, "base": a["verificacoes"],
                    "atual": b["verificacoes"], "delta": b["verificacoes"] - a["verificacoes"]})
        resultado["contagens"][classe] = resultado["contagens"].get(classe, 0) + 1
        resultado["suites"].append({"nome": nome, "classificacao": classe,
                                    "status_base": a["status"] if a else None,
                                    "status_atual": b["status"] if b else None})
    return resultado


def consolidar_qualidade(atual, base=None, percentual=20.0, minimo_segundos=1.0):
    """Consolida evidências sem alterar o resultado ou atribuir aprovação ausente."""
    if (not isinstance(atual, dict) or atual.get("versao") != 1
            or type(atual.get("completo")) is not bool
            or atual.get("escopo") not in ("integral", "seletivo")
            or not isinstance(atual.get("suites"), list)
            or not isinstance(atual.get("problemas"), list)
            or not isinstance(atual.get("projeto"), str) or not atual["projeto"]):
        raise ValueError("Relatório de qualidade exige esquema de execução com escopo e conclusão")
    if not tempo_valido(percentual) or percentual <= 0 or not tempo_valido(minimo_segundos):
        raise ValueError("Limiares inválidos")
    suites = atual["suites"]
    total, descobertas = atual.get("suites_total"), atual.get("suites_descobertas")
    if (type(total) is not int or type(descobertas) is not int
            or not 0 <= len(suites) <= total <= descobertas
            or (atual["escopo"] == "integral" and total != descobertas)
            or (atual["completo"] and len(suites) != total)):
        raise ValueError("Contagens de suítes incompatíveis")
    estados = {"aprovado": [], "falhou": [], "bloqueado": []}
    nomes = set()
    tipos = {"gameplay": {"observadas": 0, "em_suites_aprovadas": 0},
             "recursos": {"observadas": 0, "em_suites_aprovadas": 0}}
    instabilidade = {"intermitentes": [], "persistentes": [], "inconclusivas": [], "nao_repetidas": []}
    infra = []
    for item in suites:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"] or item["nome"] in nomes
                or item.get("status") not in estados or item.get("tipo") not in tipos
                or type(item.get("verificacoes")) is not int or item["verificacoes"] < 0
                or (item["status"] == "aprovado" and item["verificacoes"] == 0)
                or (item["status"] == "bloqueado" and item["verificacoes"] != 0)):
            raise ValueError("Suíte inválida, duplicada ou com contagem incompatível")
        nome, status = item["nome"], item["status"]
        nomes.add(nome)
        estados[status].append(nome)
        tipos[item["tipo"]]["observadas"] += item["verificacoes"]
        if status == "aprovado":
            tipos[item["tipo"]]["em_suites_aprovadas"] += item["verificacoes"]
        elif status == "bloqueado" or item.get("natureza") != "verificacao":
            infra.append(nome)
        categoria = {"intermitente": "intermitentes", "persistente": "persistentes",
                     "inconclusivo": "inconclusivas", "nao_repetido": "nao_repetidas"}.get(item.get("diagnostico"))
        if categoria:
            if status != "falhou":
                raise ValueError("Diagnóstico de falha incompatível com estado da suíte")
            instabilidade[categoria].append(nome)
    problemas = atual["problemas"]
    if any(not isinstance(p, dict) or p.get("status") not in ("falhou", "bloqueado") for p in problemas):
        raise ValueError("Problema de execução inválido")
    if atual["completo"]:
        codigo = 1 if estados["falhou"] or not suites or any(p["status"] == "falhou" for p in problemas) else 2 if estados["bloqueado"] or problemas else 0
        resultado = {0: "aprovado", 1: "falhou", 2: "bloqueado"}[codigo]
        if atual.get("codigo") != codigo or atual.get("status") != resultado:
            raise ValueError("Resultado final incompatível com as evidências")
    else:
        if atual.get("codigo") is not None or atual.get("status") != "em_andamento":
            raise ValueError("Relatório parcial não pode declarar resultado final")
        resultado = "incompleto"
    verificacoes = {chave: sum(t[chave] for t in tipos.values()) for chave in ("observadas", "em_suites_aprovadas")}
    verificacoes["por_tipo"] = tipos
    git = atual.get("git") or {}
    revisao_confiavel = (isinstance(git, dict) and bool(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(git.get("commit"))))
                         and git.get("sujo") is False and git.get("sparse") is False and git.get("estavel") is True)
    ressalvas = []
    if not atual["completo"]:
        ressalvas.append("execucao_incompleta")
    if atual["escopo"] != "integral":
        ressalvas.append("escopo_seletivo")
    if not revisao_confiavel:
        ressalvas.append("revisao_nao_atestada")
    if modo_execucao(atual)[0] != "sequencial":
        ressalvas.append("modo_paralelo_experimental")
    if not tipos["gameplay"]["em_suites_aprovadas"]:
        ressalvas.append("sem_gameplay_aprovado")
    comparacoes = {}
    for chave, comparar in (("revisoes", comparar_revisoes),
                             ("desempenho", lambda a, b: comparar_desempenho(a, b, percentual, minimo_segundos)),
                             ("eficiencia", comparar_eficiencia)):
        if base is None:
            comparacoes[chave] = {"status": "sem_base"}
            continue
        try:
            base_validada = consolidar_qualidade(base)
            if base_validada["resultado"] == "incompleto" or resultado == "incompleto":
                raise ValueError("Comparação exige duas execuções finais")
            dados = comparar(base, atual)
            if chave == "desempenho" and not dados["comparaveis"]:
                comparacoes[chave] = {"status": "indisponivel", "motivo": "Nenhuma suíte comparável", "dados": dados}
            else:
                comparacoes[chave] = {"status": "disponivel", "dados": dados}
        except (ValueError, KeyError, TypeError) as erro:
            comparacoes[chave] = {"status": "indisponivel", "motivo": str(erro)}
    return {"versao_qualidade": 1, "execucao": atual.get("execucao"), "projeto": atual["projeto"],
            "resultado": resultado, "codigo_original": atual.get("codigo"), "escopo": atual["escopo"],
            "fase": atual.get("fase"), "git": atual.get("git"), "ressalvas": ressalvas,
            "paralelismo": atual.get("paralelismo"),
            "evidencia_integral": resultado == "aprovado" and not ressalvas,
            "suites": {"descobertas": descobertas, "selecionadas": total, "registradas": len(suites),
                       "aprovadas": len(estados["aprovado"]), "falhas": len(estados["falhou"]),
                       "bloqueadas": len(estados["bloqueado"]), "pendentes": total - len(suites),
                       "fora_escopo": descobertas - total},
            "verificacoes": verificacoes,
            "falhas": sorted(estados["falhou"]), "bloqueios": sorted(estados["bloqueado"]),
            "instabilidade": {k: sorted(v) for k, v in instabilidade.items()},
            "infraestrutura": {"suites": sorted(infra), "problemas": problemas,
                               "copia": atual.get("copia"), "importacao": atual.get("importacao")},
            "desempenho": {**resumir_desempenho(atual), "segundos_rodada": atual.get("segundos_rodada")},
            "comparacoes": comparacoes}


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
    resumo["desempenho"] = resumir_desempenho(resumo)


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


def caminho_prioridade(valor):
    if not isinstance(valor, str) or not valor or "\\" in valor or ":" in valor or "\x00" in valor:
        raise ValueError("Caminho de prioridade inválido")
    caminho = PurePosixPath(valor)
    if caminho.is_absolute() or ".." in caminho.parts or not caminho.parts:
        raise ValueError(f"Caminho fora do projeto: {valor}")
    return caminho.as_posix()


def alteracoes_git(raiz, referencia):
    """Diferença de uma revisão até o checkout, incluindo arquivos não rastreados."""
    if Path(git_leitura(raiz, "rev-parse", "--show-toplevel")).resolve() != raiz.resolve():
        raise ValueError("O projeto precisa ser a raiz do repositório")
    commit = git_leitura(raiz, "rev-parse", "--verify", "--end-of-options", referencia + "^{commit}")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("Referência Git inválida")
    rastreados = git_leitura(raiz, "diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", commit, "--")
    novos = git_leitura(raiz, "ls-files", "--others", "--exclude-standard", "-z")
    return commit, sorted({caminho_prioridade(p) for p in (rastreados + novos).split("\x00") if p})


def priorizar_suites(raiz, suites, alterados, anterior=None):
    """Heurística determinística de ordenação, nunca filtro de execução."""
    raiz = Path(raiz).resolve()
    alterados = {caminho_prioridade(p) for p in alterados}
    historico = {}
    if anterior is not None:
        if (not isinstance(anterior, dict) or anterior.get("versao") != 1
                or anterior.get("completo", True) is not True
                or anterior.get("codigo") not in (0, 1, 2)
                or anterior.get("status") != {0: "aprovado", 1: "falhou", 2: "bloqueado"}[anterior["codigo"]]
                or not isinstance(anterior.get("projeto"), str)
                or Path(anterior["projeto"]).resolve() != raiz
                or not isinstance(anterior.get("suites"), list)):
            raise ValueError("Histórico de prioridade incompatível")
        for item in anterior["suites"]:
            if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                    or item["nome"] in historico
                    or item.get("status") not in ("aprovado", "falhou", "bloqueado")):
                raise ValueError("Histórico contém identidade ou estado inválido")
            historico[item["nome"]] = item
    cache = {}
    extensoes = {".gd", ".tscn", ".tres", ".gdshader", ".gdshaderinc", ".py", ".json", ".godot"}
    def referencias(caminho):
        if caminho in cache:
            return cache[caminho]
        cache[caminho] = set()
        local = raiz / caminho
        if local.suffix.lower() not in extensoes or not local.is_file():
            return cache[caminho]
        if not local.resolve().is_relative_to(raiz):
            raise ValueError(f"Referência fora do projeto: {caminho}")
        fonte = local.read_text(encoding="utf-8")
        for ref in re.findall(r"""["']res://([^"'\r\n]+)["']""", fonte):
            try:
                ref = caminho_prioridade(ref)
            except ValueError:
                continue
            if ref.startswith(tuple(d + "/" for d in DIRETORIOS_COPIA)) or ref in ARQUIVOS_COPIA:
                cache[caminho].add(ref)
        return cache[caminho]
    ordem = []
    for indice, suite in enumerate(suites):
        script = caminho_prioridade(suite["script"])
        diretas = referencias(script)
        visitados = {script} | diretas
        fila = list(diretas)
        while fila:
            novas = referencias(fila.pop()) - visitados
            visitados.update(novas)
            fila.extend(novas)
        diretas_alteradas = sorted(diretas & alterados)
        transitivas_alteradas = sorted((visitados - diretas - {script}) & alterados)
        script_alterado = script in alterados
        global_alterado = bool(alterados & {".regression/run.py", ".regression/project.json"}
                               or (suite["motor"] == "godot" and "project.godot" in alterados))
        previo = historico.get(suite["nome"])
        if previo and any(previo.get(k) != suite.get(k) for k in ("script", "motor", "argumentos", "protocolo", "grafico")):
            previo = None
        falha_anterior = bool(previo and previo["status"] == "falhou" and previo.get("natureza") == "verificacao")
        bloqueio_anterior = bool(previo and previo["status"] != "aprovado" and not falha_anterior)
        pontuacao = (400 * falha_anterior + 300 * script_alterado + 200 * bool(diretas_alteradas)
                     + 100 * bool(transitivas_alteradas) + 50 * bloqueio_anterior + 25 * global_alterado)
        plano = {"nome": suite["nome"], "script": script, "pontuacao": pontuacao,
                 "script_alterado": script_alterado, "referencias_diretas": diretas_alteradas,
                 "referencias_transitivas": transitivas_alteradas, "configuracao_global": global_alterado,
                 "falha_anterior": falha_anterior, "bloqueio_ou_erro_anterior": bloqueio_anterior}
        ordem.append((-pontuacao, indice, suite, plano))
    ordem.sort(key=lambda item: item[:2])
    return [i[2] for i in ordem], [i[3] for i in ordem]


def executar_tentativa(comando, copia, resultados, suite, numero, ambiente=None):
    comando = list(comando)
    sufixo = "" if numero == 1 else f"-retry-{numero - 1}"
    base = suite["nome"] + sufixo
    if "--log-file" in comando:
        comando[comando.index("--log-file") + 1] = str(resultados / (base + "-engine.log"))
    log = resultados / (base + ".log")
    execucao = (executar_processo(comando, copia, 240, log) if ambiente is None else
                executar_processo(comando, copia, 240, log, ambiente=ambiente))
    validacao = validar_saida(execucao["texto"], execucao["codigo"], suite["protocolo"])
    if execucao["timeout"]:
        validacao["status"] = "falhou"
    elif execucao["codigo"] == 2 and "DEPENDÊNCIA INDISPONÍVEL" in execucao["texto"]:
        validacao["status"] = "bloqueado"
    item = {**validacao, "numero": numero, "comando": comando, "log": str(log),
            "timeout": execucao["timeout"], "segundos": execucao["segundos"],
            "telemetria": execucao.get("telemetria")}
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


MIB = 1024 * 1024


def medir_recursos(estado):
    """Amostra local, sem dependências externas; dados indisponíveis permanecem nulos."""
    amostra = {"ram_livre": None, "cpu_logicas": os.process_cpu_count() or os.cpu_count(),
               "cpu_ocupacao": None, "disco_livre": None, "erros": []}
    try:
        amostra["disco_livre"] = shutil.disk_usage(estado).free
    except OSError as erro:
        amostra["erros"].append(f"disco: {erro}")
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
                    (nome, ctypes.c_ulonglong) for nome in
                    ("total", "available", "page_total", "page_available", "virtual_total",
                     "virtual_available", "extended_available")]

            memoria = MemoryStatus()
            memoria.length = ctypes.sizeof(memoria)
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            if kernel.GlobalMemoryStatusEx(ctypes.byref(memoria)):
                amostra["ram_livre"] = memoria.available
            else:
                amostra["erros"].append("GlobalMemoryStatusEx indisponível")

            def cpu():
                idle, system, user = (wintypes.FILETIME() for _ in range(3))
                if not kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(system), ctypes.byref(user)):
                    raise OSError("GetSystemTimes indisponível")
                valores = [(v.dwHighDateTime << 32) | v.dwLowDateTime for v in (idle, system, user)]
                return valores[0], valores[1] + valores[2]
        elif Path("/proc/meminfo").is_file():
            campos = Path("/proc/meminfo").read_text().splitlines()
            memoria = next((l.split()[1] for l in campos if l.startswith("MemAvailable:")), None)
            if memoria is not None:
                amostra["ram_livre"] = int(memoria) * 1024

            def cpu():
                valores = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
                return valores[3] + valores[4], sum(valores)
        else:
            raise OSError("Telemetria de memória/CPU não suportada neste sistema")
        idle1, total1 = cpu()
        time.sleep(0.2)
        idle2, total2 = cpu()
        if total2 > total1 and 0 <= idle2 - idle1 <= total2 - total1:
            amostra["cpu_ocupacao"] = round(1 - (idle2 - idle1) / (total2 - total1), 4)
    except (OSError, ValueError, IndexError, AttributeError) as erro:
        amostra["erros"].append(f"telemetria: {erro}")
    return amostra


def pico_ram_processo(telemetria):
    if not isinstance(telemetria, dict):
        return None
    valor = telemetria.get("pico_ram_bytes")
    if (telemetria.get("escopo") == "processo_principal"
            and telemetria.get("status") in ("disponivel", "parcial")
            and type(valor) is int and 0 < valor <= 1048576 * MIB):
        return valor
    return None


def calibrar_ram(raiz, godot, versao, suites, relatorios, piso_mib):
    """Eleva o piso a partir de picos observados, sem inferir capacidade garantida."""
    margem = 1.5
    campos = ("script", "motor", "argumentos", "protocolo", "grafico", "tipo")
    picos = {s["nome"]: [] for s in suites}
    imports = []
    aceitos = 0
    vistos = set()
    motivos = {}
    def ignorar(motivo):
        motivos[motivo] = motivos.get(motivo, 0) + 1
    def objeto_opcional(item, campo):
        valor = item.get(campo)
        if valor is None:
            return {}
        if not isinstance(valor, dict):
            raise ValueError(f"Campo {campo} invalido no historico de memoria")
        return valor
    def pico(item):
        return pico_ram_processo(objeto_opcional(item, "telemetria"))
    for rel in relatorios:
        if (not isinstance(rel, dict) or type(rel.get("versao")) is not int
                or rel["versao"] != 1 or rel.get("completo") is not True
                or type(rel.get("codigo")) is not int or rel["codigo"] not in (0, 1, 2)
                or rel.get("status") != {0: "aprovado", 1: "falhou", 2: "bloqueado"}[rel["codigo"]]
                or not isinstance(rel.get("suites"), list) or not isinstance(rel.get("execucao"), str)
                or not rel["execucao"] or not isinstance(rel.get("projeto"), str)
                or not isinstance(rel.get("godot"), str)):
            raise ValueError("Histórico de memória exige relatórios finais válidos")
        if Path(rel["projeto"]).resolve() != Path(raiz).resolve():
            ignorar("outro_projeto")
            continue
        if (rel.get("motor_versao") != versao or Path(rel["godot"]).resolve() != Path(godot).resolve()
                or escopo_processo([rel["godot"]]) != "processo_principal"):
            ignorar("motor_incompativel_ou_launcher")
            continue
        if rel["execucao"] in vistos:
            ignorar("duplicado")
            continue
        vistos.add(rel["execucao"])
        indice = {}
        for item in rel["suites"]:
            if not isinstance(item, dict) or not isinstance(item.get("nome"), str) or item["nome"] in indice:
                raise ValueError("Identidade de suíte inválida no histórico de memória")
            verificacoes = item.get("verificacoes", 0)
            if type(verificacoes) is not int or verificacoes < 0:
                raise ValueError("Contagem de verificacoes invalida no historico de memoria")
            if "timeout" in item and type(item["timeout"]) is not bool:
                raise ValueError("Timeout invalido no historico de memoria")
            objeto_opcional(item, "telemetria")
            objeto_opcional(objeto_opcional(item, "importacao"), "telemetria")
            indice[item["nome"]] = item
        aceitos += 1
        importacao = objeto_opcional(rel, "importacao")
        objeto_opcional(importacao, "telemetria")
        if importacao.get("status") == "aprovado":
            valor = pico(importacao)
            if valor is not None:
                imports.append(valor)
        for suite in suites:
            item = indice.get(suite["nome"])
            if not item or any(item.get(k) != suite.get(k) for k in campos):
                continue
            # Importação por suíte pode fornecer evidência mesmo se o teste falhou.
            imp = objeto_opcional(item, "importacao")
            if imp.get("status") == "aprovado":
                valor = pico(imp)
                if valor is not None:
                    imports.append(valor)
            if item.get("status") != "aprovado" or not item.get("verificacoes", 0) > 0 or item.get("timeout"):
                continue
            valor = pico(item)
            if valor is not None:
                picos[suite["nome"]].append(valor)
    def orcamento(valores):
        return math.ceil(max(valores) * margem / MIB) if valores else None
    importacao_mib = orcamento(imports)
    plano = []
    for suite in suites:
        valores = picos[suite["nome"]]
        observado = orcamento(valores)
        ram_mib = max(piso_mib, importacao_mib or 0, observado or 0)
        plano.append({"nome": suite["nome"], "amostras": len(valores),
                      "pico_ram_bytes": max(valores) if valores else None, "ram_mib": ram_mib,
                      "pesada": ram_mib > piso_mib, "suite_mib": observado})
    return {"margem": margem, "piso_mib": piso_mib, "relatorios_aceitos": aceitos,
            "relatorios_ignorados": motivos, "importacao_mib": importacao_mib,
            "amostras_importacao": len(imports), "suites": plano}


def decidir_jobs(amostra, maximo, bytes_copia, config, custos_ram_mib=None):
    """Limites heurísticos, não reserva efetiva de recursos do sistema."""
    ram, disco = amostra.get("ram_livre"), amostra.get("disco_livre")
    cpus, carga = amostra.get("cpu_logicas"), amostra.get("cpu_ocupacao")
    limite_ram = max(0, (ram - config["ram_reserva_mib"] * MIB) // (config["ram_por_job_mib"] * MIB)) if type(ram) is int and ram >= 0 else 0
    custos = [config["ram_por_job_mib"]] * maximo
    if custos_ram_mib is not None:
        if len(custos_ram_mib) != maximo or any(type(v) is not int or v <= 0 for v in custos_ram_mib):
            raise ValueError("Custos individuais inválidos")
        custos = [max(config["ram_por_job_mib"], v) for v in custos_ram_mib]
        limite_ram = 0
        if type(ram) is int:
            acumulado = 0
            for custo in custos:
                acumulado += custo
                if (acumulado + config["ram_reserva_mib"]) * MIB > ram:
                    break
                limite_ram += 1
    limite_disco = max(0, (disco - config["disco_reserva_mib"] * MIB) // max(1, bytes_copia)) if type(disco) is int and disco >= config["disco_reserva_mib"] * MIB else 0
    limite_cpu = max(1, math.floor(cpus * (1 - carga) / 2)) if type(cpus) is int and cpus > 0 and tempo_valido(carga) and carga <= 1 else 1
    limites = {"ram": limite_ram, "cpu": limite_cpu, "disco": limite_disco, "solicitado": maximo}
    jobs = min(limites.values())
    return {"jobs": jobs, "limites": limites, "limitantes": [k for k, v in limites.items() if v == jobs],
            "ram_lote_mib": sum(custos[:jobs]), "custos_ram_mib": custos}


def executar_suite_paralela(raiz, estado, resultados, suite, godot, limite_importacao, repeticoes):
    """Uma suíte headless por cópia fria e perfil privado; nenhum cache compartilhado."""
    pasta = resultados / "paralelo" / suite["nome"]
    pasta.mkdir(parents=True)
    progresso = pasta / "progress.json"
    item = {**suite, "status": "bloqueado", "verificacoes": 0, "diagnostico": "infraestrutura"}
    copia_info = {"status": "planejada", "segundos": None}
    importacao = {"status": "nao_executada", "segundos": None}
    problema = None
    fase = "copia"
    try:
        with tempfile.TemporaryDirectory(prefix="suite-", dir=estado) as temporario:
            local = Path(temporario)
            perfil = local / "perfil"
            perfil.mkdir()
            ambiente = {chave: str(perfil) for chave in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME",
                         "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "HOME", "TEMP", "TMP", "TMPDIR")}
            gravar_json_atomico(progresso, {"fase": fase, "suite": suite["nome"]})
            inicio = time.monotonic()
            copia = preparar_copia(raiz, local / "projeto")
            copia_info = {"status": "aprovado", "segundos": round(time.monotonic() - inicio, 3)}
            fase = "importacao"
            gravar_json_atomico(progresso, {"fase": fase, "suite": suite["nome"]})
            log = pasta / "import.log"
            proc = executar_processo([str(godot), "--headless", "--path", str(copia), "--editor", "--import",
                                     "--log-file", str(pasta / "import-engine.log")], copia, limite_importacao, log,
                                     ambiente=ambiente)
            erros = re.findall(r"(?mi)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:).*$", proc["texto"])
            ok = proc["codigo"] == 0 and not proc["timeout"] and not erros
            importacao = {"status": "aprovado" if ok else "falhou", "segundos": proc["segundos"],
                          "codigo_processo": proc["codigo"], "timeout": proc["timeout"], "erros": erros, "log": str(log),
                          "telemetria": proc.get("telemetria")}
            if not ok:
                item["motivo"] = "Importação Godot da suíte falhou"
                problema = {"status": "falhou", "fase": fase, "suite": suite["nome"], "motivo": item["motivo"]}
            else:
                fase = "suite"
                comando = [str(godot), "--path", str(copia), "--fixed-fps", "60", "--audio-driver", "Dummy",
                           "--headless", "--script", "res://" + suite["script"],
                           "--log-file", str(pasta / (suite["nome"] + "-engine.log"))]
                if suite["argumentos"]:
                    comando += ["--", *suite["argumentos"]]
                gravar_json_atomico(progresso, {"fase": fase, "suite": suite["nome"], "tentativa_atual": 1})
                primeira = executar_tentativa(comando, copia, pasta, suite, 1, ambiente)
                tentativas = [primeira]
                diagnostico = primeira["natureza"]
                if diagnostico == "verificacao":
                    diagnostico = "nao_repetido"
                    for numero in range(2, repeticoes + 2):
                        gravar_json_atomico(progresso, {"fase": fase, "suite": suite["nome"],
                                                      "tentativas": tentativas, "tentativa_atual": numero})
                        tentativa = executar_tentativa(comando, copia, pasta, suite, numero, ambiente)
                        tentativas.append(tentativa)
                        if tentativa["natureza"] == "aprovado":
                            diagnostico = "intermitente"
                            break
                        if tentativa["natureza"] != "verificacao":
                            diagnostico = "inconclusivo"
                            break
                        diagnostico = "persistente"
                item = {**suite, **primeira, "tentativas": tentativas, "diagnostico": diagnostico}
                fase = "artefatos"
                artefatos = copia / "output/validation"
                if any(artefatos.iterdir()):
                    shutil.copytree(artefatos, pasta / "artefatos")
    except (OSError, subprocess.SubprocessError) as erro:
        problema = {"status": "falhou", "fase": fase, "suite": suite["nome"], "motivo": str(erro)}
        if fase == "copia":
            copia_info.update(status="falhou", motivo=str(erro))
        elif fase == "importacao":
            importacao.update(status="falhou", motivo=str(erro))
        if item["status"] == "bloqueado":
            item["motivo"] = str(erro)
    item.update(copia=copia_info, importacao=importacao)
    gravar_json_atomico(progresso, {"fase": "finalizado", "suite": suite["nome"], "resultado": item, "problema": problema})
    return item, problema


def executar_regressao(raiz, godot, blender=None, limite_importacao=900, *, nomes=None, reexecutar=None, repeticoes=0,
                      alterados=None, historico_prioridade=None, origem_prioridade=None, jobs=1,
                      adaptativo=False, ram_reserva_mib=1024, ram_por_job_mib=1536, disco_reserva_mib=1024,
                      historicos_ram=None):
    """Importa cópia isolada e executa as suítes selecionadas, mesmo após falhas."""
    inicio_rodada = time.monotonic()
    if type(jobs) is not int or not 1 <= jobs <= 4:
        raise ValueError("Jobs deve estar entre 1 e 4")
    if type(adaptativo) is not bool or (adaptativo and jobs < 2):
        raise ValueError("Modo adaptativo exige --jobs entre 2 e 4")
    if historicos_ram is not None and not adaptativo:
        raise ValueError("Histórico de RAM exige modo adaptativo")
    config_recursos = {"ram_reserva_mib": ram_reserva_mib, "ram_por_job_mib": ram_por_job_mib,
                       "disco_reserva_mib": disco_reserva_mib}
    if any(type(v) is not int or not 1 <= v <= 1048576 for v in config_recursos.values()):
        raise ValueError("Orçamentos de recursos devem ser inteiros entre 1 e 1048576 MiB")
    if type(repeticoes) is not int or not 0 <= repeticoes <= 3:
        raise ValueError("Repetições de diagnóstico devem estar entre 0 e 3")
    raiz = Path(raiz).resolve()
    git_inicio = registrar_git(raiz)
    descobertas = descobrir_testes(raiz)
    suites = selecionar_suites(raiz, descobertas, nomes, reexecutar)
    prioridade = None
    if alterados is not None or historico_prioridade is not None:
        suites, plano = priorizar_suites(raiz, suites, alterados or [], historico_prioridade)
        prioridade = {"alterados": sorted(set(alterados or [])), "plano": plano, "origem": origem_prioridade}
    if jobs > 1 and (not suites or any(s["motor"] != "godot" or s["grafico"] for s in suites)
                     or len({s["nome"] for s in suites}) != len(suites)):
        raise ValueError("Paralelismo exige suítes Godot headless com nomes únicos; selecione apenas essas suítes")
    jobs_efetivos = min(jobs, len(suites)) if suites else 1
    seletivo = nomes is not None or reexecutar is not None
    identificador = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    resultados = raiz / ".regression/results" / identificador
    resultados.mkdir(parents=True)
    estado = raiz / ".regression/state"
    estado.mkdir(parents=True, exist_ok=True)
    resumo = {"versao": 1, "execucao": identificador, "projeto": str(raiz), "godot": str(godot),
              "suites": [], "problemas": [], "verificacoes": 0, "relatorio": str(resultados / "summary.json"),
              "git": {**git_inicio, "estavel": None}, "prioridade": prioridade,
              "paralelismo": {"jobs": jobs_efetivos, "solicitados": jobs, "modo": "copia_por_suite" if jobs > 1 else "sequencial",
                              "em_andamento": [], "adaptativo": adaptativo,
                              "config_recursos": config_recursos if adaptativo else None, "lotes": []}}
    if adaptativo:
        resumo["paralelismo"]["aprendizado_ram"] = {
            "margem": 1.5, "importacao_mib": 0, "amostras": 0, "pico_ram_bytes": None}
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
    precisa_godot = not suites or any(suite["motor"] == "godot" for suite in suites)
    disponivel = True
    if precisa_godot:
        checkpoint("versao")
        versao = executar_processo([str(godot), "--version"], raiz, 15, resultados / "godot-version.log")
        disponivel = versao["codigo"] == 0 and not versao["timeout"] and bool(re.search(r"^4\.\d+", versao["texto"]))
        resumo["motor_versao"] = versao["texto"].strip()
    else:
        resumo["motor_versao"] = None
        resumo["importacao"] = {"status": "dispensada", "motivo": "Somente suítes Blender", "segundos": None}
    custos_por_suite = {}
    if disponivel and historicos_ram is not None:
        calibracao = calibrar_ram(raiz, godot, resumo["motor_versao"], suites, historicos_ram, ram_por_job_mib)
        resumo["paralelismo"]["calibracao_ram"] = calibracao
        custos_por_suite = {p["nome"]: p["ram_mib"] for p in calibracao["suites"]}
    if disponivel:
        checkpoint("preflight_copia")
        try:
            plano = estimar_copia(raiz)
            livre = shutil.disk_usage(estado).free
            necessarios = plano["bytes"] * (1 if adaptativo else jobs_efetivos)
            resumo["copia"] = {**plano, "bytes_livres": livre, "bytes_minimos": necessarios, "status": "planejada"}
            if necessarios > livre:
                resumo["copia"].update(status="bloqueado", motivo="Espaço livre inferior ao tamanho lógico das cópias simultâneas")
        except OSError as erro:
            resumo["copia"] = {"status": "falhou", "motivo": str(erro)}
    if not disponivel:
        resumo["problemas"].append({"status": "bloqueado", "motivo": "Executável Godot 4 indisponível ou inválido"})
        resumo["suites"] = [{**suite, "status": "bloqueado", "verificacoes": 0} for suite in suites]
    elif resumo["copia"]["status"] != "planejada":
        resumo["problemas"].append({**resumo["copia"], "fase": "copia"})
        resumo["suites"] = [{**suite, "status": "bloqueado", "verificacoes": 0,
                             "motivo": resumo["copia"]["motivo"]} for suite in suites]
    elif jobs > 1:
        ordem = {s["nome"]: i for i, s in enumerate(suites)}
        # Lotes limitam simultaneamente cópias, importações e processos.
        with ThreadPoolExecutor(max_workers=jobs_efetivos) as executor:
            inicio = 0
            while inicio < len(suites):
                maximo = min(jobs_efetivos, len(suites) - inicio)
                if adaptativo:
                    amostra = medir_recursos(estado)
                    observado = resumo["paralelismo"]["aprendizado_ram"]["importacao_mib"]
                    custos = [max(observado, custos_por_suite.get(s["nome"], ram_por_job_mib))
                              for s in suites[inicio:inicio + maximo]]
                    decisao = decidir_jobs(amostra, maximo, resumo["copia"]["bytes"], config_recursos, custos_ram_mib=custos)
                    largura = decisao["jobs"]
                    resumo["paralelismo"]["lotes"].append({"inicio": inicio, **decisao, "amostra": amostra,
                                                           "ram_importacao_observada_mib": observado})
                    checkpoint("recursos")
                else:
                    largura = maximo
                lote = suites[inicio:inicio + largura]
                if not largura or resumo["copia"]["bytes"] * len(lote) > shutil.disk_usage(estado).free:
                    resumo["problemas"].append({"status": "bloqueado", "fase": "copia",
                                                "motivo": "Orçamento de recursos insuficiente para o próximo lote"})
                    resumo["suites"].extend({**s, "status": "bloqueado", "verificacoes": 0,
                                             "motivo": "Orçamento de recursos insuficiente"} for s in suites[inicio:])
                    checkpoint("suites_paralelas")
                    break
                resumo["paralelismo"]["em_andamento"] = [s["nome"] for s in lote]
                checkpoint("suites_paralelas")
                futuros = {executor.submit(executar_suite_paralela, raiz, estado, resultados, s, godot,
                                            limite_importacao, repeticoes): s for s in lote}
                for futuro in as_completed(futuros):
                    suite = futuros[futuro]
                    try:
                        item, problema = futuro.result()
                    except Exception as erro:
                        item = {**suite, "status": "falhou", "verificacoes": 0, "diagnostico": "infraestrutura"}
                        problema = {"status": "falhou", "fase": "worker", "suite": suite["nome"],
                                    "motivo": f"{type(erro).__name__}: {erro}"}
                    resumo["suites"].append(item)
                    if adaptativo and escopo_processo([godot]) == "processo_principal":
                        imp = item.get("importacao") or {}
                        pico = pico_ram_processo(imp.get("telemetria"))
                        if imp.get("status") == "aprovado" and not imp.get("timeout") and pico is not None:
                            aprendizado = resumo["paralelismo"]["aprendizado_ram"]
                            aprendizado["amostras"] += 1
                            aprendizado["pico_ram_bytes"] = max(aprendizado["pico_ram_bytes"] or 0, pico)
                            aprendizado["importacao_mib"] = math.ceil(
                                aprendizado["pico_ram_bytes"] * aprendizado["margem"] / MIB)
                    resumo["suites"].sort(key=lambda s: ordem[s["nome"]])
                    if problema:
                        resumo["problemas"].append(problema)
                    resumo["paralelismo"]["em_andamento"].remove(suite["nome"])
                    checkpoint("suites_paralelas")
                    print(f'{suite["nome"]}: {item["status"]}; {item["verificacoes"]} verificações', flush=True)
                inicio += largura
        copias = [s.get("copia", {}) for s in resumo["suites"]]
        imports = [s.get("importacao", {}) for s in resumo["suites"]]
        resumo["copia"]["status"] = ("aprovado" if all(c.get("status") == "aprovado" for c in copias)
                                      else "bloqueado" if any(p["status"] == "bloqueado" for p in resumo["problemas"])
                                      and not any(p["status"] == "falhou" for p in resumo["problemas"]) else "falhou")
        resumo["segundos_copia"] = round(sum(c["segundos"] for c in copias if tempo_valido(c.get("segundos"))), 3)
        resumo["importacao"] = {"status": ("falhou" if any(i.get("status") == "falhou" for i in imports)
                                          else "aprovado" if all(i.get("status") == "aprovado" for i in imports)
                                          else "incompleta"),
                               "segundos": round(sum(i["segundos"] for i in imports if tempo_valido(i.get("segundos"))), 3),
                               "timeout": any(i.get("timeout") for i in imports), "modo": "por_suite",
                               "importacoes": len([i for i in imports if i.get("status") in ("aprovado", "falhou")])}
    else:
        checkpoint("copia")
        with tempfile.TemporaryDirectory(prefix="copia-", dir=estado) as temporario:
            inicio_copia = time.monotonic()
            try:
                copia = preparar_copia(raiz, Path(temporario) / "projeto")
            except OSError as erro:
                copia = None
                resumo["copia"].update(status="falhou", motivo=str(erro))
                resumo["problemas"].append({**resumo["copia"], "fase": "copia"})
                resumo["suites"] = [{**suite, "status": "bloqueado", "verificacoes": 0,
                                     "motivo": "Cópia isolada falhou"} for suite in suites]
            resumo["segundos_copia"] = round(time.monotonic() - inicio_copia, 3)
            if copia is not None:
                resumo["copia"]["status"] = "aprovado"
                importacao_ok = True
                if precisa_godot:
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
                        "telemetria": importacao.get("telemetria"),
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
                        if suite["nome"] == "voxel_crowd_batch_checks":
                            # MultiMesh buffer readback requires a real renderer.
                            comando += ["--rendering-method", "forward_plus", "--resolution", "640x360"]
                        elif not suite["grafico"]:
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
    estados = [item["status"] for item in resumo["suites"] + resumo["problemas"]]
    codigo = 1 if "falhou" in estados or not suites else 2 if "bloqueado" in estados else 0
    resumo["codigo"] = codigo
    resumo["status"] = {0: "aprovado", 1: "falhou", 2: "bloqueado"}[codigo]
    git_fim = registrar_git(raiz)
    resumo["git"].update(estavel=git_inicio["commit"] is not None and git_inicio == git_fim,
                         fim=git_fim)
    resumo.update(completo=True, fase="finalizado", suite_atual=None,
                  segundos_rodada=round(time.monotonic() - inicio_rodada, 3),
                  atualizado_em=datetime.now(timezone.utc).isoformat())
    atualizar_contagens(resumo)
    gravar_json_atomico(resultados / "summary.json", resumo)
    parcial.unlink(missing_ok=True)
    print(f'REGRESSÃO ({resumo["escopo"]}): {resumo["status"]}; relatório: {resumo["relatorio"]}', flush=True)
    return codigo, resumo


DIRETORIOS_COPIA = ("scripts/vegetation_contact", "assets", "cenas", "codigo", "dados", "ferramentas", "testes", "tests", "tools")
ARQUIVOS_COPIA = ("project.godot", "icon.svg", "icon.svg.import")
IGNORAR_COPIA = shutil.ignore_patterns("*.blend", "*.blend1", "*.blend.import", "__pycache__", ".godot")


def filtro_copia(origem):
    def ignorar(pasta, nomes):
        ignorados = IGNORAR_COPIA(pasta, nomes)
        if Path(pasta).is_relative_to(origem / "tools"):
            for nome in set(nomes) - ignorados:
                item = Path(pasta) / nome
                if item.is_symlink() or getattr(item, "is_junction", lambda: False)():
                    continue
                if nome == "browser-profile" or (item / "project.godot").is_file():
                    ignorados.add(nome)
        return ignorados
    return ignorar


def estimar_copia(origem):
    """Limite inferior em bytes lógicos; não inclui blocos do FS ou cache de importação."""
    arquivos = total = 0

    ignorar = filtro_copia(origem)

    def visitar(caminho):
        nonlocal arquivos, total
        if caminho.is_symlink() or getattr(caminho, "is_junction", lambda: False)():
            raise OSError(f"Link não permitido na cópia isolada: {caminho}")
        if caminho.is_dir():
            entradas = list(caminho.iterdir())
            ignorados = ignorar(str(caminho), [p.name for p in entradas])
            for entrada in entradas:
                if entrada.name not in ignorados:
                    visitar(entrada)
        elif caminho.is_file():
            arquivos += 1
            total += caminho.stat().st_size
        else:
            raise OSError(f"Entrada não regular: {caminho}")

    for nome in DIRETORIOS_COPIA + ARQUIVOS_COPIA:
        caminho = origem / nome
        if caminho.exists() or caminho.is_symlink():
            visitar(caminho)
    return {"arquivos": arquivos, "bytes": total}


def preparar_copia(origem, destino):
    """Copia recursos de execução; nunca reaproveita relatórios antigos."""
    destino.mkdir(parents=True, exist_ok=True)
    for nome in DIRETORIOS_COPIA:
        if (origem / nome).is_dir():
            shutil.copytree(origem / nome, destino / nome, ignore=filtro_copia(origem))
    for nome in ARQUIVOS_COPIA:
        if (origem / nome).is_file():
            shutil.copy2(origem / nome, destino / nome)
    (destino / "output/validation").mkdir(parents=True)
    return destino


def escopo_processo(comando):
    nome = Path(str(comando[0]).replace("\\", "/")).name.lower()
    return "launcher_console" if nome.startswith("godot") and nome.endswith("_console.exe") else "processo_principal"


def telemetria_indisponivel(motivo):
    return {"status": "indisponivel", "escopo": "processo_principal",
            "pico_ram_bytes": None, "cpu_segundos": None, "motivo": motivo}


def medir_processo(processo):
    """Windows: consulta o handle do filho, ainda válido após wait()."""
    if os.name != "nt":
        return telemetria_indisponivel("Coleta individual nativa implementada apenas no Windows")
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (nome, ctypes.c_size_t) for nome in
            ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
             "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
             "PagefileUsage", "PeakPagefileUsage")]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = wintypes.HANDLE(int(processo._handle))
    contadores = Counters()
    contadores.cb = ctypes.sizeof(contadores)
    tempos = [wintypes.FILETIME() for _ in range(4)]
    ram = cpu = None
    motivos = []
    if psapi.GetProcessMemoryInfo(handle, ctypes.byref(contadores), contadores.cb):
        ram = contadores.PeakWorkingSetSize or None
        if ram is None:
            motivos.append("Pico de memória não registrado")
    else:
        motivos.append(f"GetProcessMemoryInfo: {ctypes.get_last_error()}")
    if kernel.GetProcessTimes(handle, *[ctypes.byref(t) for t in tempos]):
        cpu = round(sum((t.dwHighDateTime << 32) | t.dwLowDateTime for t in tempos[2:]) / 10000000, 6)
    else:
        motivos.append(f"GetProcessTimes: {ctypes.get_last_error()}")
    return {"status": "disponivel" if ram is not None and cpu is not None else
            "parcial" if ram is not None or cpu is not None else "indisponivel",
            "escopo": "processo_principal", "pico_ram_bytes": ram, "cpu_segundos": cpu,
            "motivo": "; ".join(motivos) if motivos else None}


def executar_processo(comando, cwd, limite, log, ambiente=None):
    """Captura stdout/stderr juntos; mata somente a árvore filha no timeout."""
    inicio = time.monotonic()
    resultado = {"codigo": 1, "timeout": False, "comando": list(comando),
                 "telemetria": telemetria_indisponivel("Processo não iniciado")}
    with Path(log).open("w", encoding="utf-8") as arquivo:
        try:
            processo = subprocess.Popen(comando, cwd=cwd, stdout=arquivo, stderr=subprocess.STDOUT,
                                        env={**os.environ, "PYTHONIOENCODING": "utf-8", **(ambiente or {})})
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
            try:
                resultado["telemetria"] = medir_processo(processo)
            except (OSError, ValueError, AttributeError) as erro:
                resultado["telemetria"] = telemetria_indisponivel(str(erro))
        except OSError as erro:
            resultado["codigo"] = 2
            arquivo.write(f"DEPENDÊNCIA INDISPONÍVEL: {erro}\n")
    resultado["texto"] = Path(log).read_text(encoding="utf-8", errors="replace")
    duracao = time.monotonic() - inicio
    resultado["segundos"] = round(duracao, 3)
    telemetria = resultado["telemetria"]
    telemetria["escopo"] = escopo_processo(comando)
    cpu = telemetria.get("cpu_segundos")
    telemetria["cpu_media_percentual_um_nucleo"] = round(100 * cpu / duracao, 2) if cpu is not None and duracao > 0 else None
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
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1,
                        help="Paralelismo opcional de suítes Godot headless, uma cópia fria por suíte.")
    parser.add_argument("--adaptive-jobs", action="store_true", help="Ajusta a concorrência antes de cada lote.")
    parser.add_argument("--ram-history", type=Path, action="append",
                        help="Relatório final para calibrar RAM; repita para incluir vários.")
    parser.add_argument("--ram-reserve-mib", type=int, default=1024)
    parser.add_argument("--ram-per-job-mib", type=int, default=1536)
    parser.add_argument("--disk-reserve-mib", type=int, default=1024)
    parser.add_argument("--diagnose-retries", type=int, choices=range(4), default=0,
                        help="Até 3 repetições diagnósticas de falhas de verificações; nunca altera a reprovação original.")
    selecao = parser.add_mutually_exclusive_group()
    selecao.add_argument("--suite", action="append", help="Nome exato da suíte; repita para selecionar várias.")
    selecao.add_argument("--rerun-failed", type=Path, help="Reexecuta suítes falhas ou bloqueadas de um summary.json final do mesmo projeto.")
    selecao.add_argument("--list-suites", action="store_true", help="Lista suítes descobertas sem importar nem executar.")
    selecao.add_argument("--compare-performance", nargs=2, type=Path, metavar=("BASE", "ATUAL"),
                         help="Compara dois relatórios finais, sem executar Godot.")
    selecao.add_argument("--compare-revisions", nargs=2, type=Path, metavar=("BASE", "ATUAL"),
                         help="Compara resultados de dois commits com relatórios integrais e checkout limpo.")
    selecao.add_argument("--quality-report", type=Path, metavar="ATUAL",
                         help="Consolida um relatório final ou parcial sem executar testes.")
    selecao.add_argument("--benchmark-base", nargs="+", type=Path, metavar="RELATORIO",
                         help="Serie base de pelo menos tres relatorios finais para benchmark offline.")
    parser.add_argument("--benchmark-current", nargs="+", type=Path, metavar="RELATORIO",
                        help="Serie atual de pelo menos tres relatorios; exige --benchmark-base.")
    selecao.add_argument("--plan-priority", action="store_true", help="Mostra a ordem sugerida sem executar testes.")
    parser.add_argument("--prioritize-from", help="Revisão Git de referência para priorizar arquivos alterados.")
    parser.add_argument("--priority-history", type=Path, help="Relatório final anterior para priorizar falhas.")
    parser.add_argument("--baseline", type=Path, help="Relatório final de referência para --quality-report.")
    parser.add_argument("--slowdown-percent", type=float, default=20.0)
    parser.add_argument("--min-delta-seconds", type=float, default=1.0)
    argumentos = parser.parse_args()
    if bool(argumentos.benchmark_base) != bool(argumentos.benchmark_current):
        parser.error("--benchmark-base e --benchmark-current devem ser usados juntos")
    if argumentos.benchmark_base and (argumentos.jobs != 1 or argumentos.adaptive_jobs or argumentos.ram_history
                                     or argumentos.prioritize_from or argumentos.priority_history or argumentos.baseline
                                     or any(getattr(argumentos, k) != parser.get_default(k) for k in (
                                         "godot", "blender", "import_timeout", "diagnose_retries",
                                         "ram_reserve_mib", "ram_per_job_mib", "disk_reserve_mib",
                                         "slowdown_percent", "min_delta_seconds"))):
        parser.error("Benchmark offline nao aceita opcoes de execucao, prioridade ou baseline")
    if argumentos.benchmark_base:
        try:
            base = [json.loads(p.read_text(encoding="utf-8")) for p in argumentos.benchmark_base]
            atual = [json.loads(p.read_text(encoding="utf-8")) for p in argumentos.benchmark_current]
            dados = comparar_benchmarks(base, atual)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as erro:
            parser.error(str(erro))
        dados["relatorios_base"] = [str(p.resolve()) for p in argumentos.benchmark_base]
        dados["relatorios_atual"] = [str(p.resolve()) for p in argumentos.benchmark_current]
        print(json.dumps(dados, ensure_ascii=True, indent=2))
        raise SystemExit(0)
    if argumentos.import_timeout <= 0:
        parser.error("--import-timeout deve ser positivo")
    if argumentos.ram_history and not argumentos.adaptive_jobs:
        parser.error("--ram-history exige --adaptive-jobs")
    if argumentos.adaptive_jobs and argumentos.jobs < 2:
        parser.error("--adaptive-jobs exige --jobs entre 2 e 4")
    if argumentos.jobs > 1 and (argumentos.list_suites or argumentos.plan_priority or argumentos.quality_report
                                or argumentos.compare_revisions or argumentos.compare_performance):
        parser.error("--jobs só se aplica à execução de suítes")
    raiz = Path(__file__).resolve().parents[1]
    alterados, historico, origem = None, None, None
    if argumentos.prioritize_from or argumentos.priority_history or argumentos.plan_priority:
        if argumentos.quality_report or argumentos.compare_revisions or argumentos.compare_performance or argumentos.list_suites:
            parser.error("Prioridade não se combina com modos de consulta de relatórios ou listagem")
        try:
            origem = {}
            if argumentos.prioritize_from:
                commit, alterados = alteracoes_git(raiz, argumentos.prioritize_from)
                origem["commit_base"] = commit
            if argumentos.priority_history:
                historico = json.loads(argumentos.priority_history.read_text(encoding="utf-8"))
                if not isinstance(historico, dict):
                    raise ValueError("Histórico inválido")
                origem["relatorio"] = str(argumentos.priority_history.resolve())
            if argumentos.plan_priority:
                _, plano = priorizar_suites(raiz, descobrir_testes(raiz), alterados or [], historico)
                print(json.dumps({"origem": origem, "alterados": alterados or [], "plano": plano}, ensure_ascii=True, indent=2))
                raise SystemExit(0 if plano else 1)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as erro:
            parser.error(str(erro))
    if argumentos.baseline is not None and argumentos.quality_report is None:
        parser.error("--baseline exige --quality-report")
    if argumentos.quality_report:
        try:
            atual = json.loads(argumentos.quality_report.read_text(encoding="utf-8"))
            base = json.loads(argumentos.baseline.read_text(encoding="utf-8")) if argumentos.baseline else None
            qualidade = consolidar_qualidade(atual, base, argumentos.slowdown_percent, argumentos.min_delta_seconds)
        except (OSError, ValueError, KeyError, TypeError) as erro:
            parser.error(str(erro))
        qualidade["relatorio_atual"] = str(argumentos.quality_report.resolve())
        qualidade["relatorio_base"] = str(argumentos.baseline.resolve()) if argumentos.baseline else None
        print(json.dumps(qualidade, ensure_ascii=True, indent=2))
        raise SystemExit(0)
    if argumentos.compare_revisions:
        try:
            base, atual = (json.loads(p.read_text(encoding="utf-8")) for p in argumentos.compare_revisions)
            comparacao = comparar_revisoes(base, atual)
        except (OSError, ValueError, KeyError, TypeError) as erro:
            parser.error(str(erro))
        comparacao["relatorio_base"], comparacao["relatorio_atual"] = [str(p.resolve()) for p in argumentos.compare_revisions]
        comparacao["arquivos_alterados"] = None
        if Path(base["projeto"]).resolve() == raiz:
            try:
                diferencas = git_leitura(raiz, "diff", "--no-ext-diff", "--no-renames", "--name-status",
                                        comparacao["commit_base"], comparacao["commit_atual"], "--").splitlines()
                comparacao["arquivos_alterados"] = diferencas[:500]
                comparacao["total_arquivos_alterados"] = len(diferencas)
            except (OSError, subprocess.SubprocessError):
                pass
        print(json.dumps(comparacao, ensure_ascii=True, indent=2))
        raise SystemExit(0)
    if argumentos.compare_performance:
        try:
            base, atual = (json.loads(p.read_text(encoding="utf-8")) for p in argumentos.compare_performance)
            comparacao = comparar_desempenho(base, atual, argumentos.slowdown_percent, argumentos.min_delta_seconds)
        except (OSError, ValueError, KeyError, TypeError) as erro:
            parser.error(str(erro))
        comparacao["relatorio_base"], comparacao["relatorio_atual"] = [str(p.resolve()) for p in argumentos.compare_performance]
        print(json.dumps(comparacao, ensure_ascii=True, indent=2))
        raise SystemExit(0 if comparacao["comparaveis"] else 1)
    if argumentos.list_suites:
        suites = descobrir_testes(raiz)
        for suite in suites:
            print(f'{suite["nome"]} | {suite["script"]} | {suite["motor"]} {" ".join(suite["argumentos"])}')
        print(f"Total: {len(suites)}")
        raise SystemExit(0 if suites else 1)
    try:
        historicos_ram = [json.loads(p.read_text(encoding="utf-8")) for p in argumentos.ram_history] if argumentos.ram_history else None
        codigo, _ = executar_regressao(raiz, argumentos.godot, argumentos.blender, argumentos.import_timeout,
                                       nomes=argumentos.suite, reexecutar=argumentos.rerun_failed,
                                       repeticoes=argumentos.diagnose_retries, alterados=alterados,
                                       historico_prioridade=historico, origem_prioridade=origem, jobs=argumentos.jobs,
                                       adaptativo=argumentos.adaptive_jobs, ram_reserva_mib=argumentos.ram_reserve_mib,
                                       ram_por_job_mib=argumentos.ram_per_job_mib, disco_reserva_mib=argumentos.disk_reserve_mib,
                                       historicos_ram=historicos_ram)
    except (ValueError, OSError) as erro:
        parser.error(str(erro))
    raise SystemExit(codigo)

