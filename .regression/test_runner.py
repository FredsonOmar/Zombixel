"""Testes do contrato do runner; fixtures não são resultados de gameplay."""
import importlib.util
from pathlib import Path
import unittest
import os

MOTOR_GODOT = os.environ.get("GODOT_EXE") or os.environ.get("GODOT_BIN") or "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"

PASTA_ESTADO = Path(__file__).parent / "state"
PASTA_ESTADO.mkdir(exist_ok=True)


class TesteValidacao(unittest.TestCase):
    def test_importacao_fria_tem_orcamento_explicito(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        calls = []
        def execute(command, cwd, limit, log):
            calls.append((list(command), limit))
            text = "4.7.2.stable\n" if "--version" in command else "" if "--import" in command else "PASS fixture\nRESULT {\"passed\":[\"fixture\"],\"failed\":[]}\n"
            return {"codigo": 0, "texto": text, "timeout": False, "segundos": 0.01}
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root/"tests").mkdir()
            (root/"tests/fixture_checks.gd").write_text('extends SceneTree\n# RESULT ', encoding="utf-8")
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe")
                self.assertEqual(code, 0, report)
                self.assertEqual([limit for command, limit in calls if "--import" in command], [900])
                calls.clear()
                code, report = runner.executar_regressao(root, "fixture-godot.exe", limite_importacao=1200)
                self.assertEqual(code, 0, report)
                self.assertEqual([limit for command, limit in calls if "--import" in command], [1200])
                self.assertEqual([limit for command, limit in calls if "--script" in command], [240])

    def test_multimesh_usa_renderizador_real(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        calls = []
        def execute(command, cwd, limit, log):
            calls.append(list(command))
            text = "4.7.2.stable\n" if "--version" in command else "" if "--import" in command else 'PASS fixture\nRESULT {"passed":["fixture"],"failed":[]}\n'
            return {"codigo": 0, "texto": text, "timeout": False, "segundos": 0.01}
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root/"testes").mkdir()
            for name in ("voxel_crowd_batch_checks", "ordinary_checks"):
                (root/"testes"/(name+".gd")).write_text("extends SceneTree\n# RESULT ", encoding="utf-8")
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe")
            self.assertEqual(code, 0, report)
            batch = next(c for c in calls if "res://testes/voxel_crowd_batch_checks.gd" in c)
            ordinary = next(c for c in calls if "res://testes/ordinary_checks.gd" in c)
            self.assertNotIn("--headless", batch)
            self.assertEqual(batch[batch.index("--rendering-method")+1], "forward_plus")
            self.assertIn("--headless", ordinary)

    def test_marcador_e_contagem_reais_sao_obrigatorios(self):
        caminho = Path(__file__).with_name("run.py")
        self.assertTrue(caminho.is_file(), "Runner ainda não implementado")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        resultado = runner.validar_saida("PASS: cenário\nCHECKS: 1 | FAILURES: 0\n", 0, "checks")
        self.assertEqual(resultado["status"], "aprovado")
        self.assertEqual(resultado["verificacoes"], 1)
        self.assertEqual(runner.validar_saida("", 0, "checks")["status"], "falhou")

    def test_erro_godot_nao_passa_com_codigo_zero(self):
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        for erro in ("SCRIPT ERROR: Invalid call", "ERROR: Failed loading resource", "Parse Error: inválido"):
            with self.subTest(erro=erro):
                self.assertEqual(runner.validar_saida("PASS: cenário\nCHECKS: 1 | FAILURES: 0\n" + erro, 0, "checks")["status"], "falhou")

    def test_protocolos_existentes_e_consistencia_das_contagens(self):
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        casos = [
            ('PASS um\nRESULT {"passed":["um"],"failed":[]}\n', "json", 1),
            ('PASS um\nANIMATION RESULT {"failed":[]}\n', "json", 1),
            ('GODOT GLB READY: tijolo | meshes=1\nGODOT MASONRY IMPORT FAILURES: 0\n', "masonry", 1),
            ('Ran 2 tests in 0.1s\n\nOK\n', "unittest", 2),
        ]
        for texto, protocolo, quantidade in casos:
            with self.subTest(protocolo=protocolo):
                resultado = runner.validar_saida(texto, 0, protocolo)
                self.assertEqual(resultado["status"], "aprovado")
                self.assertEqual(resultado["verificacoes"], quantidade)
        for texto, protocolo in [
            ('CHECKS: 0 | FAILURES: 0', "checks"),
            ('PASS: um\nCHECKS: 2 | FAILURES: 0', "checks"),
            ('PASS um\nRESULT {"passed":[],"failed":[]}', "json"),
            ('PASS um\nRESULT inválido', "json"),
            ('Ran 0 tests in 0s\nOK', "unittest"),
        ]:
            with self.subTest(texto=texto):
                self.assertEqual(runner.validar_saida(texto, 0, protocolo)["status"], "falhou")

    def test_calibracao_historica_preserva_piso_e_rejeita_launcher(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        raiz = PASTA_ESTADO.resolve()
        godot = str(raiz / "Godot.exe")
        suites = [{"nome": n, "script": "tests/"+n+".gd", "motor": "godot",
                   "argumentos": [], "protocolo": "checks", "grafico": False, "tipo": "gameplay"} for n in ("a", "b", "c")]
        def t(mib, escopo="processo_principal"):
            return {"status": "disponivel", "escopo": escopo, "pico_ram_bytes": mib*1024*1024}
        base = {"versao": 1, "completo": True, "status": "aprovado", "codigo": 0,
                "projeto": str(raiz), "godot": godot, "motor_versao": "4.7.2.stable",
                "importacao": {"status": "aprovado", "telemetria": t(1800)}, "execucao": "base",
                "suites": [{**suites[0], "status": "aprovado", "verificacoes": 1, "telemetria": t(2400)},
                           {**suites[1], "status": "aprovado", "verificacoes": 1, "telemetria": t(9000, "launcher_console")},
                           {**suites[2], "status": "aprovado", "verificacoes": 1, "telemetria": t(400)}]}
        plano = runner.calibrar_ram(raiz, godot, "4.7.2.stable", suites, [base], 1536)
        self.assertEqual(plano["importacao_mib"], 2700)
        self.assertEqual([p["ram_mib"] for p in plano["suites"]], [3600, 2700, 2700])
        self.assertEqual([p["amostras"] for p in plano["suites"]], [1, 0, 1])
        self.assertTrue(plano["suites"][0]["pesada"])
        sem = runner.calibrar_ram(raiz, godot, "4.8", suites, [base], 1536)
        self.assertEqual([p["ram_mib"] for p in sem["suites"]], [1536]*3)
        self.assertEqual(sem["relatorios_aceitos"], 0)
        repetido = runner.calibrar_ram(raiz, godot, "4.7.2.stable", suites, [base, base], 1536)
        self.assertEqual(repetido["suites"][0]["amostras"], 1)
        with self.assertRaises(ValueError):
            runner.calibrar_ram(raiz, godot, "4.7.2.stable", suites, [{**base, "completo": False}], 1536)

    def test_calibracao_rejeita_historico_com_tipos_invalidos(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        raiz = PASTA_ESTADO.resolve()
        godot = str(raiz / "Godot.exe")
        suite = {"nome": "a", "script": "tests/a.gd", "motor": "godot",
                 "argumentos": [], "protocolo": "checks", "grafico": False, "tipo": "gameplay"}
        item = {**suite, "status": "aprovado", "verificacoes": 1}
        base = {"versao": 1, "completo": True, "status": "aprovado", "codigo": 0,
                "projeto": str(raiz), "godot": godot, "motor_versao": "4.7.2.stable",
                "execucao": "base", "suites": [item]}
        casos = [
            {"codigo": False}, {"versao": True}, {"importacao": "erro"},
            {"importacao": {"status": "aprovado", "telemetria": []}},
            {"suites": [{**item, "verificacoes": "1"}]},
            {"suites": [{**item, "verificacoes": True}]},
            {"suites": [{**item, "verificacoes": -1}]},
            {"suites": [{**item, "timeout": "false"}]},
            {"suites": [{**item, "telemetria": 123}]},
            {"suites": [{**item, "importacao": ["erro"]}]},
        ]
        for alteracao in casos:
            with self.subTest(alteracao=alteracao), self.assertRaises(ValueError):
                runner.calibrar_ram(raiz, godot, "4.7.2.stable", [suite], [{**base, **alteracao}], 1536)
        plano = runner.calibrar_ram(raiz, godot, "4.7.2.stable", [suite],
                                   [{**base, "importacao": None, "suites": [{**item, "telemetria": None}]}], 1536)
        self.assertEqual(plano["suites"][0]["ram_mib"], 1536)
        self.assertEqual(plano["suites"][0]["amostras"], 0)

    def test_calibracao_lote_respeita_custo_individual_e_ordem(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        mib = 1024*1024
        amostra = {"ram_livre": 6144*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.1,
                   "disco_livre": 16384*mib}
        config = {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024}
        d = runner.decidir_jobs(amostra, 3, 1024*mib, config, custos_ram_mib=[3600, 1536, 1536])
        self.assertEqual(d["jobs"], 1)
        self.assertEqual(d["ram_lote_mib"], 3600)
        self.assertEqual(runner.decidir_jobs(amostra, 3, 1024*mib, config, custos_ram_mib=[6000, 1536, 1536])["jobs"], 0)
        self.assertEqual(runner.decidir_jobs(amostra, 3, 1024*mib, config, custos_ram_mib=[100, 100, 100])["jobs"], 3)

    def test_calibracao_integrada_ajusta_lotes_e_preserva_escopo(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks", "c_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            godot = str(root / "Godot.exe")
            suites = runner.descobrir_testes(root)
            historico = {"versao": 1, "completo": True, "status": "aprovado", "codigo": 0,
                         "projeto": str(root), "godot": godot, "motor_versao": "4.7.2.stable",
                         "execucao": "fixture", "suites": [{**suites[0], "status": "aprovado",
                         "verificacoes": 1, "telemetria": {"status": "disponivel",
                         "escopo": "processo_principal", "pico_ram_bytes": 3000*1024*1024}}]}
            amostra = {"ram_livre": 6144*1024*1024, "cpu_logicas": 16,
                       "cpu_ocupacao": 0.1, "disco_livre": 16384*1024*1024}
            def execute(command, cwd, limit, log):
                return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
            def worker(raiz, estado, resultados, suite, godot, limite, repeticoes):
                return {**suite, "status": "aprovado", "verificacoes": 1,
                        "copia": {"status": "aprovado", "segundos": 0.1},
                        "importacao": {"status": "aprovado", "segundos": 0.2}}, None
            with patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner, "medir_recursos", return_value=amostra), \
                 patch.object(runner, "executar_suite_paralela", side_effect=worker):
                code, report = runner.executar_regressao(root, godot, jobs=3, adaptativo=True, historicos_ram=[historico])
            self.assertEqual(code, 0)
            self.assertEqual(report["escopo"], "integral")
            self.assertEqual([l["jobs"] for l in report["paralelismo"]["lotes"]], [1, 2])
            self.assertEqual(report["paralelismo"]["lotes"][0]["ram_lote_mib"], 4500)
            self.assertEqual(report["verificacoes"], 3)
            self.assertEqual(report["paralelismo"]["calibracao_ram"]["relatorios_aceitos"], 1)

    def test_telemetria_processo_real_e_ausencia_explicita(self):
        import tempfile
        import sys
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            proc = runner.executar_processo([sys.executable, "-c", "x=bytearray(32*1024*1024); sum(range(3000000))"],
                                           root, 10, root / "processo.log")
            self.assertEqual(proc["codigo"], 0)
            metrica = proc["telemetria"]
            self.assertEqual(metrica["escopo"], "processo_principal")
            if os.name == "nt":
                self.assertEqual(metrica["status"], "disponivel", metrica)
                self.assertGreaterEqual(metrica["pico_ram_bytes"], 32*1024*1024)
                self.assertGreater(metrica["cpu_segundos"], 0)
            else:
                self.assertEqual(metrica["status"], "indisponivel")
            ausente = runner.executar_processo([str(root/"ausente.exe")], root, 10, root/"ausente.log")
            self.assertEqual(ausente["codigo"], 2)
            self.assertIsNone(ausente["telemetria"]["pico_ram_bytes"])
            self.assertEqual(ausente["telemetria"]["status"], "indisponivel")
            with patch.object(runner, "medir_processo", side_effect=OSError("fixture")):
                proc = runner.executar_processo([sys.executable, "-c", "print('ok')"], root, 10, root/"erro.log")
            self.assertEqual(proc["codigo"], 0)
            self.assertIn("fixture", proc["telemetria"]["motivo"])

    def test_telemetria_agrega_etapas_sem_duplicar_tentativas(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        def t(ram, cpu):
            return {"status": "disponivel", "pico_ram_bytes": ram, "cpu_segundos": cpu}
        a = {"nome": "a", "status": "aprovado", "segundos": 2, "telemetria": t(100, 1),
             "tentativas": [{"telemetria": t(100, 1)}, {"telemetria": t(200, 2)}]}
        b = {"nome": "b", "status": "bloqueado", "verificacoes": 0}
        resumo = {"suites": [a, b], "importacao": {"telemetria": t(300, 3)}}
        m = runner.resumir_telemetria(resumo)
        self.assertEqual(m["suites"]["pico_ram_bytes"], 100)
        self.assertEqual(m["suites"]["cpu_segundos"], 1)
        self.assertEqual(m["suites"]["medidos"], 1)
        self.assertEqual(m["repeticoes"]["cpu_segundos"], 2)
        self.assertEqual(m["importacoes"]["pico_ram_bytes"], 300)
        self.assertEqual(m["importacoes"]["cpu_segundos"], 3)
        self.assertIsNone(runner.resumir_telemetria({"suites": [b]})["suites"]["pico_ram_bytes"])
        paralelo = {"suites": [{**a, "importacao": {"telemetria": t(300, 3)}},
                                {**b, "importacao": {"telemetria": t(400, 4)}}],
                    "importacao": {"modo": "por_suite"}}
        m = runner.resumir_telemetria(paralelo)
        self.assertEqual(m["importacoes"]["pico_ram_bytes"], 400)
        self.assertEqual(m["importacoes"]["cpu_segundos"], 7)
        wrapper = {**t(900, 9), "escopo": "launcher_console"}
        m = runner.resumir_telemetria({"suites": [{**a, "telemetria": wrapper}], "importacao": {"telemetria": wrapper}})
        self.assertIsNone(m["suites"]["pico_ram_bytes"])
        self.assertIsNone(m["importacoes"]["cpu_segundos"])
        self.assertEqual(m["suites"]["launchers_excluidos"], 1)
        self.assertEqual(runner.escopo_processo(["Godot_v4.7.2-stable_win64_console.exe"]), "launcher_console")
        self.assertEqual(runner.escopo_processo(["Godot_v4.7.2-stable_win64.exe"]), "processo_principal")

    def test_adaptativo_limites_de_ram_cpu_disco_e_dados_ausentes(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        mib = 1024 * 1024
        amostra = {"ram_livre": 8192*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.25,
                   "disco_livre": 8192*mib}
        config = {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024}
        def decidir(**mudancas):
            return runner.decidir_jobs({**amostra, **mudancas}, 4, 1024*mib, config)
        self.assertEqual(decidir()["jobs"], 4)
        self.assertEqual(decidir(ram_livre=4096*mib)["jobs"], 2)
        self.assertEqual(decidir(cpu_ocupacao=0.95)["jobs"], 1)
        self.assertEqual(decidir(disco_livre=3072*mib)["jobs"], 2)
        self.assertEqual(decidir(ram_livre=2048*mib)["jobs"], 0)
        self.assertEqual(decidir(ram_livre=None)["jobs"], 0)
        self.assertEqual(decidir(cpu_ocupacao=None)["jobs"], 1)
        self.assertEqual(decidir(disco_livre=1500*mib)["jobs"], 0)

    def test_resumo_gargalos_distingue_empates_e_telemetria_ausente(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        mib = 1024*1024
        amostra = {"ram_livre": 8192*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.1,
                   "disco_livre": 8192*mib}
        config = {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024}
        def lote(maximo, **mudancas):
            dados = {**amostra, **mudancas}
            return {**runner.decidir_jobs(dados, maximo, 1024*mib, config), "amostra": dados}
        lotes = [lote(4), lote(4, ram_livre=4096*mib, disco_livre=3072*mib),
                 lote(2, cpu_ocupacao=None), lote(1, cpu_ocupacao=0.99),
                 lote(2, ram_livre=None), lote(2, disco_livre=1024*mib)]
        paralelo = {"adaptativo": True, "lotes": lotes}
        dados = runner.resumir_gargalos({"paralelismo": paralelo})
        self.assertEqual(dados["status"], "disponivel")
        self.assertEqual(dados["decisoes"], 6)
        self.assertEqual(dados["reduzidas"], 2)
        self.assertEqual(dados["bloqueadas"], 2)
        self.assertEqual(dados["sem_restricao"], 2)
        self.assertEqual(dados["limitacoes_por_recurso"], {"ram": 2, "cpu": 1, "disco": 2})
        self.assertEqual(dados["sem_telemetria"], {"ram": 1, "cpu": 1, "disco": 0})
        self.assertEqual(dados["limitacoes_sem_telemetria"], {"ram": 1, "cpu": 1, "disco": 0})
        self.assertEqual(dados["predominantes"], ["ram", "disco"])
        self.assertEqual(dados["empates"], 1)
        self.assertEqual(runner.resumir_gargalos({})["status"], "nao_aplicavel")
        self.assertEqual(runner.resumir_gargalos({"paralelismo": {"adaptativo": True, "lotes": []}})["status"],
                         "sem_decisoes")
        self.assertEqual(runner.resumir_gargalos({"paralelismo": {"adaptativo": True,
                         "lotes": [{"jobs": 1}]}})["status"], "indisponivel")

    def test_recomendacoes_recursos_exigem_evidencia_e_preservam_reservas(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        mib = 1024*1024
        config = {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024}
        amostra = {"ram_livre": 4096*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.1,
                   "disco_livre": 16384*mib}
        def lote(maximo, **mudancas):
            dados = {**amostra, **mudancas}
            return {**runner.decidir_jobs(dados, maximo, 1024*mib, config), "amostra": dados}
        def recomendar(lotes, completo=True, **extra):
            rel = {"completo": completo, "paralelismo": {"adaptativo": True, "solicitados": 4,
                   "jobs": 4, "config_recursos": config, "lotes": lotes}, **extra}
            return runner.recomendar_recursos(rel, runner.resumir_gargalos(rel))
        dados = recomendar([lote(4), lote(4), lote(1)])
        self.assertEqual(dados["status"], "disponivel")
        self.assertEqual(dados["jobs_candidato"], 2)
        self.assertEqual(dados["config_recursos_preservada"], config)
        self.assertIn("liberar_ram", dados["acoes"])
        self.assertIsNone(recomendar([lote(4)])["jobs_candidato"])
        self.assertIsNone(recomendar([lote(4), lote(4, ram_livre=16384*mib)])["jobs_candidato"])
        self.assertIsNone(recomendar([lote(4), lote(4, cpu_ocupacao=None)])["jobs_candidato"])
        self.assertIsNone(recomendar([lote(4), lote(4, disco_livre=1024*mib)])["jobs_candidato"])
        self.assertIn("liberar_disco", recomendar([lote(4, disco_livre=1024*mib)])["acoes"])
        self.assertIn("verificar_telemetria", recomendar([lote(4, ram_livre=None)])["acoes"])
        self.assertNotIn("liberar_ram", recomendar([lote(4, ram_livre=None)])["acoes"])
        self.assertIsNone(recomendar([lote(4, cpu_ocupacao=0.99)]*2)["jobs_candidato"])
        self.assertEqual(recomendar([lote(4)]*2, completo=False)["status"], "provisorio")
        self.assertIsNone(recomendar([lote(4)]*2, completo=False)["jobs_candidato"])
        bloqueado = recomendar([lote(4)]*2, problemas=[{"status": "bloqueado", "fase": "copia"}])
        self.assertIsNone(bloqueado["jobs_candidato"])
        self.assertEqual(bloqueado["motivo_jobs"], "bloqueio_execucao")
        self.assertEqual(recomendar([])["status"], "sem_decisoes")
        self.assertEqual(config, {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024})

    def test_adaptativo_reavalia_lotes_e_bloqueia_restante_sem_ocultar_resultados(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks", "c_checks", "d_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            mib = 1024*1024
            amostra = {"ram_livre": 4096*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.2,
                       "disco_livre": 8192*mib}
            amostras = [amostra, {**amostra, "cpu_ocupacao": 0.95}, {**amostra, "ram_livre": 1024*mib}]
            def execute(command, cwd, limit, log):
                return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
            def worker(raiz, estado, resultados, suite, godot, limite, repeticoes):
                return {**suite, "status": "aprovado", "verificacoes": 1,
                        "copia": {"status": "aprovado", "segundos": 0.1},
                        "importacao": {"status": "aprovado", "segundos": 0.2}}, None
            with patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner, "medir_recursos", side_effect=amostras), \
                 patch.object(runner, "executar_suite_paralela", side_effect=worker) as w:
                code, report = runner.executar_regressao(root, "fixture-godot.exe", jobs=4, adaptativo=True)
            self.assertEqual(code, 2, report)
            self.assertEqual(w.call_count, 3)
            self.assertEqual([l["jobs"] for l in report["paralelismo"]["lotes"]], [2, 1, 0])
            self.assertEqual(report["verificacoes"], 3)
            self.assertEqual([s["status"] for s in report["suites"]], ["aprovado"]*3+["bloqueado"])
            self.assertEqual(report["importacao"]["status"], "incompleta")
            self.assertEqual(report["paralelismo"]["em_andamento"], [])
            gargalos = report["desempenho"]["gargalos_recursos"]
            self.assertEqual(gargalos["decisoes"], 3)
            self.assertEqual(gargalos["reduzidas"], 2)
            self.assertEqual(gargalos["bloqueadas"], 1)
            self.assertEqual(gargalos["limitacoes_por_recurso"], {"ram": 2, "cpu": 1, "disco": 0})
            self.assertEqual(runner.consolidar_qualidade(report)["desempenho"]["gargalos_recursos"], gargalos)
            recomendacoes = report["desempenho"]["recomendacoes_recursos"]
            self.assertEqual(recomendacoes["status"], "disponivel")
            self.assertIsNone(recomendacoes["jobs_candidato"])
            self.assertIn("liberar_ram", recomendacoes["acoes"])
            self.assertIn("reduzir_carga_cpu", recomendacoes["acoes"])
            self.assertEqual(runner.consolidar_qualidade(report)["desempenho"]["recomendacoes_recursos"], recomendacoes)

    def test_adaptativo_aprende_pico_de_importacao_entre_lotes(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks", "c_checks", "d_checks", "e_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            mib = 1024*1024
            amostra = {"ram_livre": 6144*mib, "cpu_logicas": 16, "cpu_ocupacao": 0.1,
                       "disco_livre": 16384*mib}
            def execute(command, cwd, limit, log):
                return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
            def worker(raiz, estado, resultados, suite, godot, limite, repeticoes):
                nome = suite["nome"]
                pico = {"a_checks": 2000, "b_checks": 9000, "c_checks": 1000,
                        "d_checks": 9000, "e_checks": 3000}[nome]
                telemetria = {"status": "disponivel", "escopo": "launcher_console" if nome == "b_checks"
                              else "processo_principal", "pico_ram_bytes": pico*mib}
                falhou = nome == "d_checks"
                return {**suite, "status": "bloqueado" if falhou else "aprovado",
                        "verificacoes": 0 if falhou else 1,
                        "telemetria": None if falhou else {"status": "disponivel", "escopo": "processo_principal",
                                       "pico_ram_bytes": 12000*mib},
                        "copia": {"status": "aprovado", "segundos": 0.1},
                        "importacao": {"status": "falhou" if nome == "d_checks" else "aprovado",
                                       "segundos": 0.2, "telemetria": telemetria}}, (
                            {"status": "falhou", "fase": "importacao", "suite": nome} if falhou else None)
            with patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner, "medir_recursos", return_value=amostra), \
                 patch.object(runner, "executar_suite_paralela", side_effect=worker):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", jobs=2, adaptativo=True)
            self.assertEqual(code, 1)
            paralelo = report["paralelismo"]
            self.assertEqual([l["jobs"] for l in paralelo["lotes"]], [2, 1, 1, 1])
            self.assertEqual([l["ram_importacao_observada_mib"] for l in paralelo["lotes"]], [0, 3000, 3000, 3000])
            self.assertEqual(paralelo["aprendizado_ram"]["importacao_mib"], 4500)
            self.assertEqual(paralelo["aprendizado_ram"]["amostras"], 3)
            self.assertEqual(report["verificacoes"], 4)
            legado = {**report, "paralelismo": {k: v for k, v in paralelo.items() if k != "aprendizado_ram"}}
            self.assertNotEqual(runner.modo_execucao(report), runner.modo_execucao(legado))

    def test_paralelo_isola_copias_perfis_e_preserva_falha(self):
        import tempfile
        import threading
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            barreira = threading.Barrier(2, timeout=5)
            copias, perfis = [], []
            def execute(command, cwd, limit, log, ambiente=None):
                if "--version" in command:
                    texto, code = "4.7.2.stable", 0
                elif "--import" in command:
                    texto, code = "", 0
                else:
                    copias.append(str(cwd))
                    perfis.append(ambiente["APPDATA"])
                    barreira.wait()
                    fail = "res://tests/b_checks.gd" in command
                    texto, code = ("FAIL um\nCHECKS: 1 | FAILURES: 1", 1) if fail else ("PASS um\nCHECKS: 1 | FAILURES: 0", 0)
                return {"codigo": code, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", jobs=2)
            self.assertEqual(code, 1, report)
            self.assertEqual(len(set(copias)), 2)
            self.assertEqual(len(set(perfis)), 2)
            self.assertEqual(report["paralelismo"]["jobs"], 2)
            self.assertEqual([s["nome"] for s in report["suites"]], ["a_checks", "b_checks"])
            self.assertEqual(report["verificacoes"], 2)
            self.assertEqual(report["suites"][1]["status"], "falhou")
            self.assertFalse(any(Path(p).exists() for p in copias))
            self.assertEqual(report["copia"]["bytes_minimos"], 2 * report["copia"]["bytes"])
            from collections import namedtuple
            Disk = namedtuple("Disk", "total used free")
            with patch.object(runner.shutil, "disk_usage", return_value=Disk(100, 75, 25)), \
                 patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner, "executar_suite_paralela") as worker:
                code, report = runner.executar_regressao(root, "fixture-godot.exe", jobs=2)
            worker.assert_not_called()
            self.assertEqual(code, 2)
            self.assertEqual(report["copia"]["status"], "bloqueado")
            with self.assertRaises(ValueError):
                runner.executar_regressao(root, "fixture-godot.exe", jobs=5)
            (root / "tests/prototype_checks.gd").write_text("extends SceneTree", encoding="utf-8")
            with self.assertRaises(ValueError):
                runner.executar_regressao(root, "fixture-godot.exe", jobs=2)

    def test_paralelo_real_godot_isola_user_e_artefatos(self):
        import tempfile
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Fixture parallel"\nconfig/use_custom_user_dir=true\nconfig/custom_user_dir_name="regression-parallel-fixture"\n', encoding="utf-8")
            for nome in ("a_checks", "b_checks"):
                (root / "tests" / (nome + ".gd")).write_text(
                    'extends SceneTree\nfunc _initialize():\n'
                    '\tvar path = "user://same.txt"\n'
                    '\tvar empty = not FileAccess.file_exists(path)\n'
                    '\tvar file = FileAccess.open(path, FileAccess.WRITE)\n'
                    f'\tfile.store_string("{nome}")\n\tfile.close()\n'
                    '\tOS.delay_msec(200)\n'
                    f'\tvar ok = empty and FileAccess.get_file_as_string(path) == "{nome}" and OS.get_user_data_dir().contains("/perfil/")\n'
                    '\tvar out = FileAccess.open("res://output/validation/same.txt", FileAccess.WRITE)\n'
                    f'\tout.store_string("{nome}")\n\tout.close()\n'
                    '\tprint("PASS: fixture" if ok else "FAIL: fixture")\n'
                    '\tprint("CHECKS: 1 | FAILURES: " + str(0 if ok else 1))\n'
                    '\tquit(0 if ok else 1)\n', encoding="utf-8")
            code, report = runner.executar_regressao(root, MOTOR_GODOT, jobs=2)
            self.assertEqual(code, 0, report)
            self.assertEqual(report["importacao"]["importacoes"], 2)
            self.assertEqual(report["verificacoes"], 2)
            pasta = Path(report["relatorio"]).parent / "paralelo"
            for nome in ("a_checks", "b_checks"):
                self.assertEqual((pasta / nome / "artefatos/same.txt").read_text(encoding="utf-8"), nome)
                self.assertTrue((pasta / nome / "progress.json").is_file())
            self.assertFalse(runner.consolidar_qualidade(report)["evidencia_integral"])
            self.assertFalse((root / "output").exists())

    def test_paralelo_importacao_falha_bloqueia_apenas_sua_suite(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            def execute(command, cwd, limit, log, ambiente=None):
                if "--version" in command:
                    texto, code = "4.7.2.stable", 0
                elif "--import" in command:
                    texto, code = ("ERROR: fixture", 1) if "a_checks" in str(log) else ("", 0)
                else:
                    self.assertIn("res://tests/b_checks.gd", command)
                    texto, code = "PASS um\nCHECKS: 1 | FAILURES: 0", 0
                return {"codigo": code, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", jobs=2)
            self.assertEqual(code, 1)
            self.assertEqual([s["status"] for s in report["suites"]], ["bloqueado", "aprovado"])
            self.assertEqual(report["verificacoes"], 1)
            self.assertEqual(report["importacao"]["status"], "falhou")

    def test_prioridade_referencias_transitivas_e_historico_sem_excluir_suites(self):
        import tempfile
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            (root / "codigo").mkdir()
            for nome, fonte in (
                ("a_checks", 'extends SceneTree'),
                ("b_checks", 'extends SceneTree\nconst Dep = preload("res://codigo/meio.gd")'),
                ("c_checks", 'extends SceneTree\nconst Dep = preload("res://codigo/alvo.gd")'),
                ("d_checks", 'extends SceneTree'),
            ):
                (root / "tests" / (nome + ".gd")).write_text(fonte, encoding="utf-8")
            (root / "codigo/meio.gd").write_text('extends Node\nconst Dep = preload("res://codigo/alvo.gd")', encoding="utf-8")
            (root / "codigo/alvo.gd").write_text('extends Node\nconst Dep = preload("res://codigo/meio.gd")', encoding="utf-8")
            suites = runner.descobrir_testes(root)
            anterior = {"versao": 1, "completo": True, "codigo": 1, "status": "falhou",
                        "projeto": str(root), "suites": [{**suites[3], "status": "falhou", "natureza": "verificacao"}]}
            ordenadas, plano = runner.priorizar_suites(root, suites, ["codigo/alvo.gd"], anterior)
            self.assertEqual([s["nome"] for s in ordenadas], ["d_checks", "c_checks", "b_checks", "a_checks"])
            self.assertEqual(len(plano), 4)
            self.assertEqual(plano[1]["referencias_diretas"], ["codigo/alvo.gd"])
            self.assertEqual(plano[2]["referencias_transitivas"], ["codigo/alvo.gd"])
            self.assertEqual(plano[3]["pontuacao"], 0)
            self.assertEqual(set(s["nome"] for s in ordenadas), set(s["nome"] for s in suites))
            with self.assertRaises(ValueError):
                runner.priorizar_suites(root, suites, [], {**anterior, "completo": False})
            with self.assertRaises(ValueError):
                runner.priorizar_suites(root, suites, ["../fora.gd"])

    def test_prioridade_git_inclui_alteracoes_locais_sem_mutacao(self):
        import tempfile
        import subprocess
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT).strip()
            git("init", "-q")
            for nome in ("modificado.gd", "removido.gd", "stage.gd"):
                (root / nome).write_text("antes", encoding="utf-8")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture")
            (root / "modificado.gd").write_text("depois", encoding="utf-8")
            (root / "removido.gd").unlink()
            (root / "stage.gd").write_text("stage", encoding="utf-8")
            git("add", "stage.gd")
            (root / " novo teste.gd").write_text("novo", encoding="utf-8")
            estado = git("status", "--porcelain")
            commit, alterados = runner.alteracoes_git(root, "HEAD")
            self.assertEqual(commit, git("rev-parse", "HEAD"))
            self.assertEqual(alterados, [" novo teste.gd", "modificado.gd", "removido.gd", "stage.gd"])
            self.assertEqual(estado, git("status", "--porcelain"))

    def test_prioridade_ordem_real_e_escopo_integral_preservado(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            ordem = []
            def execute(command, cwd, limit, log):
                if "--version" in command:
                    texto = "4.7.2.stable"
                elif "--import" in command:
                    texto = ""
                else:
                    ordem.append(command[command.index("--script")+1])
                    texto = "PASS um\nCHECKS: 1 | FAILURES: 0"
                return {"codigo": 0, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", alterados=["tests/b_checks.gd"])
            self.assertEqual(code, 0)
            self.assertEqual(ordem, ["res://tests/b_checks.gd", "res://tests/a_checks.gd"])
            self.assertEqual(report["escopo"], "integral")
            self.assertEqual(report["suites_total"], 2)
            self.assertEqual(report["prioridade"]["plano"][0]["nome"], "b_checks")
            self.assertEqual(report["verificacoes"], 2)

    def test_qualidade_consolidada_nao_confunde_bloqueio_com_cobertura(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        suites = [
            {"nome": "passou", "tipo": "gameplay", "status": "aprovado", "verificacoes": 10, "segundos": 4},
            {"nome": "instavel", "tipo": "gameplay", "status": "falhou", "verificacoes": 3,
             "diagnostico": "intermitente", "natureza": "verificacao", "segundos": 5,
             "tentativas": [{"segundos": 5}, {"segundos": 2}]},
            {"nome": "erro", "tipo": "gameplay", "status": "falhou", "verificacoes": 2,
             "diagnostico": "infraestrutura", "natureza": "infraestrutura"},
            {"nome": "bloqueio", "tipo": "recursos", "status": "bloqueado", "verificacoes": 0}]
        relatorio = {"versao": 1, "completo": True, "status": "falhou", "codigo": 1,
                     "escopo": "seletivo", "suites_descobertas": 8, "suites_total": 4,
                     "suites": suites, "problemas": [], "projeto": str(PASTA_ESTADO.resolve()),
                     "git": {"commit": "a"*40, "sujo": False, "sparse": True, "estavel": True}}
        qualidade = runner.consolidar_qualidade(relatorio)
        self.assertEqual(qualidade["resultado"], "falhou")
        self.assertFalse(qualidade["evidencia_integral"])
        self.assertEqual(qualidade["suites"], {"descobertas": 8, "selecionadas": 4, "registradas": 4,
            "aprovadas": 1, "falhas": 2, "bloqueadas": 1, "pendentes": 0, "fora_escopo": 4})
        self.assertEqual(qualidade["verificacoes"]["observadas"], 15)
        self.assertEqual(qualidade["verificacoes"]["em_suites_aprovadas"], 10)
        self.assertEqual(qualidade["instabilidade"]["intermitentes"], ["instavel"])
        self.assertEqual(qualidade["infraestrutura"]["suites"], ["bloqueio", "erro"])
        self.assertEqual(qualidade["desempenho"]["segundos_repeticoes"], 2)
        self.assertEqual(qualidade["comparacoes"]["revisoes"]["status"], "sem_base")
        parcial = {**relatorio, "completo": False, "status": "em_andamento", "codigo": None,
                   "suites": suites[:1]}
        p = runner.consolidar_qualidade(parcial)
        self.assertEqual(p["resultado"], "incompleto")
        self.assertEqual(p["suites"]["pendentes"], 3)
        self.assertFalse(p["evidencia_integral"])
        with self.assertRaises(ValueError):
            runner.consolidar_qualidade({**relatorio, "status": "aprovado", "codigo": 0})

    def test_qualidade_com_base_incompativel_preserva_resultado_atual(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        suite = {"nome": "a", "tipo": "gameplay", "status": "aprovado", "verificacoes": 1,
                 "segundos": 1, "script": "tests/a.gd", "argumentos": [], "motor": "godot",
                 "protocolo": "checks", "grafico": False, "timeout": False}
        atual = {"versao": 1, "completo": True, "status": "aprovado", "codigo": 0,
                 "escopo": "integral", "suites_descobertas": 1, "suites_total": 1,
                 "suites": [suite], "problemas": [], "projeto": str(PASTA_ESTADO.resolve()),
                 "motor_versao": "4.7.2.stable",
                 "git": {"commit": "a"*40, "sujo": False, "sparse": False, "estavel": True}}
        base = {**atual, "git": {**atual["git"], "commit": "b"*40},
                "suites": [{**suite, "segundos": 3}]}
        q = runner.consolidar_qualidade(atual, base)
        self.assertTrue(q["evidencia_integral"])
        self.assertEqual(q["comparacoes"]["desempenho"]["status"], "disponivel")
        self.assertEqual(q["comparacoes"]["desempenho"]["dados"]["mais_rapidas"], 1)
        self.assertEqual(q["comparacoes"]["revisoes"]["dados"]["contagens"], {"aprovada": 1})
        paralelo = {**base, "paralelismo": {"modo": "copia_por_suite", "jobs": 2}}
        q = runner.consolidar_qualidade(atual, paralelo)
        self.assertEqual(q["comparacoes"]["revisoes"]["status"], "indisponivel")
        self.assertEqual(q["comparacoes"]["desempenho"]["status"], "indisponivel")
        q = runner.consolidar_qualidade(atual, {**base, "motor_versao": "4.8"})
        self.assertEqual(q["resultado"], "aprovado")
        self.assertEqual(q["comparacoes"]["revisoes"]["status"], "indisponivel")
        self.assertEqual(q["comparacoes"]["desempenho"]["status"], "indisponivel")
        self.assertFalse(runner.consolidar_qualidade({**atual, "git": None})["evidencia_integral"])

    def test_comparacao_eficiencia_separa_tempo_parede_e_custo_importacao(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        suites = [{"nome": n, "tipo": "gameplay", "status": "aprovado", "verificacoes": 10,
                   "segundos": 20, "script": "tests/"+n+".gd", "argumentos": [], "motor": "godot",
                   "protocolo": "checks", "grafico": False, "timeout": False} for n in ("a", "b")]
        base = {"versao": 1, "execucao": "base", "completo": True, "status": "aprovado", "codigo": 0,
                "escopo": "seletivo", "suites_descobertas": 3, "suites_total": 2,
                "suites": suites, "problemas": [], "projeto": str(PASTA_ESTADO.resolve()),
                "godot": "Godot.exe", "motor_versao": "4.7.2.stable",
                "git": {"commit": "a"*40, "sujo": False, "sparse": False, "estavel": True},
                "segundos_rodada": 60, "segundos_copia": 2, "copia": {"status": "aprovado"},
                "importacao": {"status": "aprovado", "segundos": 15, "timeout": False}}
        atual = {**base, "execucao": "atual", "segundos_rodada": 40, "segundos_copia": 4,
                 "paralelismo": {"modo": "copia_por_suite", "jobs": 2, "solicitados": 2},
                 "importacao": {"status": "aprovado", "segundos": 30, "timeout": False,
                                "modo": "por_suite", "importacoes": 2}}
        dados = runner.comparar_eficiencia(base, atual)
        self.assertEqual(dados["tempo_parede"]["delta_segundos"], -20)
        self.assertEqual(dados["tempo_parede"]["aceleracao"], 1.5)
        self.assertEqual(dados["tempo_parede"]["variacao_percentual"], -33.33)
        self.assertEqual(dados["importacao"]["delta_segundos"], 15)
        self.assertEqual(dados["importacao"]["quantidade_atual"], 2)
        self.assertEqual(dados["copia"]["delta_segundos"], 2)
        self.assertEqual(dados["suites"]["delta_segundos"], 0)
        self.assertEqual(runner.consolidar_qualidade(atual, base)["comparacoes"]["eficiencia"]["dados"], dados)
        self.assertEqual(runner.consolidar_qualidade(atual, base)["comparacoes"]["desempenho"]["status"], "indisponivel")
        self.assertEqual(runner.comparar_eficiencia(atual, base)["tempo_parede"]["aceleracao"], 0.6667)
        for invalido in (
            {**atual, "completo": False}, {**atual, "execucao": "base"},
            {**atual, "git": {**atual["git"], "commit": "b"*40}},
            {**atual, "git": {**atual["git"], "sparse": True}},
            {**atual, "godot": "Godot_console.exe"}, {**atual, "segundos_rodada": 0},
            {**atual, "suites": list(reversed(suites))},
            {**atual, "suites": [{**suites[0], "verificacoes": 11}, suites[1]]},
            {**atual, "suites": [{**suites[0], "tentativas": [{}, {}]}, suites[1]]},
            {**atual, "importacao": {**atual["importacao"], "importacoes": 1}},
            {**atual, "problemas": [{"status": "bloqueado"}], "codigo": 2, "status": "bloqueado"},
        ):
            with self.subTest(invalido=invalido), self.assertRaises(ValueError):
                runner.comparar_eficiencia(base, invalido)
        with self.assertRaises(ValueError):
            runner.comparar_eficiencia(base, {**base, "execucao": "outra"})

    def test_benchmark_series_mediana_variacao_e_compatibilidade(self):
        import copy
        import json
        import subprocess
        import sys
        import tempfile
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        suites = [{"nome": n, "tipo": "gameplay", "status": "aprovado", "verificacoes": 10,
                   "segundos": 20, "script": "tests/"+n+".gd", "argumentos": [], "motor": "godot",
                   "protocolo": "checks", "grafico": False, "timeout": False} for n in ("a", "b")]
        def rel(nome, tempo, paralelo=False):
            return {"versao": 1, "execucao": nome, "completo": True, "status": "aprovado", "codigo": 0,
                    "escopo": "seletivo", "suites_descobertas": 2, "suites_total": 2,
                    "suites": copy.deepcopy(suites), "problemas": [], "projeto": str(PASTA_ESTADO.resolve()),
                    "godot": "Godot.exe", "motor_versao": "4.7.2.stable",
                    "git": {"commit": "a"*40, "sujo": False, "sparse": False, "estavel": True},
                    "segundos_rodada": tempo, "segundos_copia": 2, "copia": {"status": "aprovado"},
                    "paralelismo": {"modo": "copia_por_suite", "jobs": 2, "solicitados": 2} if paralelo else
                                    {"modo": "sequencial", "jobs": 1, "solicitados": 1},
                    "importacao": {"status": "aprovado", "segundos": 15, "timeout": False,
                                   **({"modo": "por_suite", "importacoes": 2} if paralelo else {})}}
        base = [rel("b"+str(i), t) for i, t in enumerate((60, 62, 90))]
        atual = [rel("a"+str(i), t, True) for i, t in enumerate((40, 42, 44))]
        dados = runner.comparar_benchmarks(base, atual)
        self.assertEqual(dados["tempo_parede"]["base"]["mediana"], 62)
        self.assertEqual(dados["tempo_parede"]["base"]["mad"], 2)
        self.assertEqual(dados["tempo_parede"]["atual"]["mediana"], 42)
        self.assertEqual(dados["tempo_parede"]["aceleracao_mediana"], 1.4762)
        self.assertEqual(dados["tempo_parede"]["classificacao"], "atual_menor_sem_sobreposicao")
        self.assertEqual(dados["concorrencia"]["base"][0]["larguras_planejadas"], [1, 1])
        self.assertEqual(dados["concorrencia"]["atual"][0]["larguras_planejadas"], [2])
        config = {"ram_reserva_mib": 1024, "ram_por_job_mib": 1536, "disco_reserva_mib": 1024}
        def adaptativo(r, larguras):
            inicio, lotes = 0, []
            for largura in larguras:
                maximo = min(2, 2 - inicio)
                lotes.append({"inicio": inicio, "jobs": largura,
                              "limites": {"ram": largura, "cpu": 8, "disco": 8, "solicitado": maximo}})
                inicio += largura
            return {**r, "paralelismo": {**r["paralelismo"], "adaptativo": True,
                     "config_recursos": config, "lotes": lotes, "em_andamento": []}}
        adaptados = [adaptativo(r, l) for r, l in zip(atual, ([1, 1], [2], [1, 1]))]
        for invalido in (None, [], {"adaptativo": "false"}, {"adaptativo": True, "lotes": None},
                         {"adaptativo": True, "lotes": [None]}, {"adaptativo": True, "lotes": [{}]}):
            with self.subTest(paralelismo=invalido), self.assertRaisesRegex(ValueError, "Paralelismo|Lotes"):
                runner.comparar_benchmarks(base, [*adaptados[:2], {**atual[2], "paralelismo": invalido}])
        variavel = runner.comparar_benchmarks(base, adaptados)
        self.assertEqual([r["larguras_planejadas"] for r in variavel["concorrencia"]["atual"]],
                         [[1, 1], [2], [1, 1]])
        self.assertEqual(variavel["concorrencia"]["atual"][0]["origem"], "lotes_registrados")
        for larguras in ([1], [2, 1], [0, 2], [3]):
            with self.subTest(larguras=larguras), self.assertRaises(ValueError):
                runner.comparar_benchmarks(base, [*adaptados[:2], adaptativo(atual[2], larguras)])
        self.assertEqual(variavel["concorrencia"]["atual"][0]["largura_media"], 1)
        self.assertEqual(variavel["concorrencia"]["atual"][1]["largura_maxima"], 2)
        self.assertEqual(dados["gargalos"]["base"]["status"], "nao_aplicavel")
        self.assertEqual(dados["gargalos"]["atual"]["status"], "nao_aplicavel")
        self.assertEqual(variavel["gargalos"]["atual"]["status"], "indisponivel")
        medidos = copy.deepcopy(adaptados)
        for r in medidos:
            for lote in r["paralelismo"]["lotes"]:
                lote["amostra"] = {"ram_livre": 4096*1024*1024, "cpu_logicas": 16,
                                   "cpu_ocupacao": 0.1, "disco_livre": 16384*1024*1024}
        medidos[2]["paralelismo"]["lotes"][0]["amostra"]["ram_livre"] = None
        g = runner.comparar_benchmarks(base, medidos)["gargalos"]["atual"]
        self.assertEqual(g["status"], "disponivel")
        self.assertEqual(g["rodadas_com_diagnostico"], 3)
        self.assertEqual(g["decisoes"], 5)
        self.assertEqual(g["reduzidas"], 2)
        self.assertEqual(g["percentual_decisoes_restritas"], 40)
        self.assertEqual(g["limitacoes_por_recurso"], {"ram": 2, "cpu": 0, "disco": 0})
        self.assertEqual(g["limitacoes_sem_telemetria"], {"ram": 1, "cpu": 0, "disco": 0})
        self.assertEqual(g["rodadas_com_restricao"], 2)
        self.assertEqual(g["predominantes"], ["ram"])
        parcial = runner.comparar_benchmarks(base, [*medidos[:2], adaptados[2]])["gargalos"]["atual"]
        self.assertEqual(parcial["status"], "parcial")
        self.assertEqual(parcial["rodadas_com_diagnostico"], 2)
        self.assertEqual(parcial["rodadas_sem_diagnostico"], 1)
        self.assertEqual(parcial["decisoes"], 3)
        self.assertEqual(parcial["percentual_decisoes_restritas"], 33.33)
        self.assertEqual(variavel["concorrencia"]["base"][0]["origem"], "plano_inferido")
        for campo, valor in (("inicio", 1), ("limites", {"ram": 0, "cpu": 8, "disco": 8, "solicitado": 2})):
            invalido = copy.deepcopy(adaptados[2])
            invalido["paralelismo"]["lotes"][0][campo] = valor
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                runner.comparar_benchmarks(base, [*adaptados[:2], invalido])
        invalido = copy.deepcopy(adaptados[2])
        invalido["paralelismo"]["em_andamento"] = ["b"]
        with self.assertRaises(ValueError):
            runner.comparar_benchmarks(base, [*adaptados[:2], invalido])
        sobreposicao = [rel("x"+str(i), t, True) for i, t in enumerate((40, 42, 80))]
        self.assertEqual(runner.comparar_benchmarks(base, sobreposicao)["tempo_parede"]["classificacao"],
                         "intervalos_sobrepostos")
        for invalidos in (atual[:2], [atual[0]]*3, [*atual[:2], {**atual[2], "execucao": "b0"}],
                          [*atual[:2], {**atual[2], "paralelismo": {"modo": "copia_por_suite", "jobs": 1}}],
                          [*atual[:2], {**atual[2], "git": {**atual[2]["git"], "commit": "b"*40}}]):
            with self.assertRaises(ValueError):
                runner.comparar_benchmarks(base, invalidos)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as temp:
            caminhos = []
            for r in base+atual:
                p = Path(temp)/ (r["execucao"]+".json")
                p.write_text(json.dumps(r), encoding="utf-8")
                caminhos.append(str(p))
            cmd = [sys.executable, str(Path(__file__).with_name("run.py")),
                   "--benchmark-base", *caminhos[:3], "--benchmark-current", *caminhos[3:]]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["tempo_parede"], dados["tempo_parede"])
            for opcoes in (["--jobs", "2"], ["--diagnose-retries", "1"],
                           ["--ram-reserve-mib", "2048"], ["--import-timeout", "0"]):
                proc = subprocess.run(cmd + opcoes, capture_output=True, text=True, timeout=15)
                self.assertEqual(proc.returncode, 2, (opcoes, proc.stdout, proc.stderr))

    def test_comparacao_revisoes_distingue_regressoes_e_cobertura(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        def suite(nome, status="aprovado", verificacoes=10, natureza="aprovado"):
            return {"nome": nome, "script": "tests/" + nome + ".gd", "argumentos": [],
                    "motor": "godot", "protocolo": "checks", "grafico": False, "tipo": "gameplay",
                    "status": status, "verificacoes": verificacoes, "natureza": natureza}
        base = {"versao": 1, "completo": True, "codigo": 1, "status": "falhou",
                "projeto": str(PASTA_ESTADO.resolve()), "motor_versao": "4.7.2.stable", "escopo": "integral",
                "git": {"commit": "a"*40, "sujo": False, "sparse": False, "estavel": True},
                "suites": [suite("regrediu"), suite("corrigiu", "falhou", natureza="verificacao"),
                           suite("infra"), suite("cobertura"), suite("ausente")]}
        atual = {**base, "git": {**base["git"], "commit": "b"*40},
                 "suites": [suite("regrediu", "falhou", natureza="verificacao"), suite("corrigiu"),
                            suite("infra", "falhou", 0, "infraestrutura"),
                            suite("cobertura", verificacoes=12), suite("novo")]}
        resultado = runner.comparar_revisoes(base, atual)
        self.assertEqual(resultado["contagens"]["nova_falha"], 1)
        self.assertEqual(resultado["contagens"]["corrigida"], 1)
        self.assertEqual(resultado["contagens"]["infraestrutura"], 1)
        self.assertEqual(resultado["contagens"]["nova_suite"], 1)
        self.assertEqual(resultado["contagens"]["suite_ausente"], 1)
        self.assertEqual(resultado["mudancas_verificacoes"], [{"nome": "cobertura", "base": 10, "atual": 12, "delta": 2}])
        for alterado in ({**atual, "completo": False}, {**atual, "escopo": "seletivo"},
                         {**atual, "git": {**atual["git"], "sujo": True}},
                         {**atual, "git": {**atual["git"], "estavel": False}},
                         {**atual, "git": {**atual["git"], "sparse": True}}):
            with self.assertRaises(ValueError):
                runner.comparar_revisoes(base, alterado)

    def test_revisao_git_registra_commit_e_sujeira_sem_modificar_repo(self):
        import tempfile
        import subprocess
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT).strip()
            git("init", "-q")
            (root / "fixture.txt").write_text("original", encoding="utf-8")
            git("add", "fixture.txt")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture")
            antes = runner.registrar_git(root)
            self.assertEqual(antes["commit"], git("rev-parse", "HEAD"))
            self.assertFalse(antes["sujo"])
            (root / "fixture.txt").write_text("alterado", encoding="utf-8")
            depois = runner.registrar_git(root)
            self.assertTrue(depois["sujo"])
            self.assertEqual(antes["commit"], depois["commit"])
            self.assertIsNone(runner.registrar_git(root / "nao-existe")["commit"])

    def test_blender_isolado_nao_consulta_nem_importa_godot(self):
        import tempfile
        import sys
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tests/modelo_checks.py").write_text("import bpy", encoding="utf-8")
            calls = []
            def execute(command, cwd, limit, log):
                calls.append(command)
                return {"codigo": 0, "texto": "Ran 1 test in 0.1s\nOK\n",
                        "timeout": False, "segundos": 0.1}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "godot-ausente.exe", blender=sys.executable)
            self.assertEqual(code, 0, report)
            self.assertEqual(len(calls), 1)
            self.assertIn("--python-expr", calls[0])
            self.assertEqual(report["importacao"]["status"], "dispensada")
            self.assertEqual(report["verificacoes_gameplay"], 0)
            self.assertEqual(report["verificacoes_recursos"], 1)

    def test_preflight_copia_exclui_cache_e_bloqueia_disco_insuficiente(self):
        import tempfile
        import shutil
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tests/a_checks.gd").write_bytes(b"extends SceneTree")
            (root / "assets/.godot").mkdir(parents=True)
            (root / "assets/.godot/cache.bin").write_bytes(b"x" * 1024)
            (root / "assets/fonte.blend").write_bytes(b"x" * 2048)
            (root / "assets/modelo.glb").write_bytes(b"x" * 64)
            plano = runner.estimar_copia(root)
            self.assertEqual(plano["arquivos"], 2)
            self.assertEqual(plano["bytes"], 64 + len(b"extends SceneTree"))
            destino = root / "copia-teste"
            runner.preparar_copia(root, destino)
            self.assertFalse((destino / "assets/.godot").exists())
            self.assertTrue((destino / "assets/modelo.glb").exists())
            def execute(command, cwd, limit, log):
                self.assertIn("--version", command)
                return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner.shutil, "disk_usage", return_value=shutil._ntuple_diskusage(100, 99, 1)), \
                 patch.object(runner, "preparar_copia") as copiar:
                code, report = runner.executar_regressao(root, "fixture-godot.exe")
            copiar.assert_not_called()
            self.assertEqual(code, 2, report)
            self.assertEqual(report["copia"]["status"], "bloqueado")
            self.assertEqual(report["suites"][0]["status"], "bloqueado")
            self.assertEqual(report["verificacoes"], 0)
            with patch.object(runner, "executar_processo", side_effect=execute), \
                 patch.object(runner, "preparar_copia", side_effect=OSError("fixture: falha de escrita")):
                code, report = runner.executar_regressao(root, "fixture-godot.exe")
            self.assertEqual(code, 1, report)
            self.assertEqual(report["copia"]["status"], "falhou")
            self.assertEqual(report["suites"][0]["status"], "bloqueado")
            self.assertTrue(report["completo"])
            self.assertTrue(Path(report["relatorio"]).is_file())
            self.assertFalse(Path(report["relatorio"]).with_name("partial.json").exists())

    def test_comparacao_desempenho_filtra_amostras_e_sinaliza_variacoes(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        def suite(nome, segundos, **changes):
            return {"nome": nome, "script": "tests/" + nome + ".gd", "motor": "godot",
                    "argumentos": [], "protocolo": "checks", "grafico": False,
                    "status": "aprovado", "verificacoes": 10, "segundos": segundos,
                    "timeout": False, **changes}
        base = {"versao": 1, "projeto": str(PASTA_ESTADO.resolve()), "motor_versao": "4.7.2.stable",
                "completo": True, "codigo": 0, "status": "aprovado",
                "suites": [suite("lento", 10), suite("rapido", 10), suite("ruido", 0.1),
                           suite("mudou", 10), suite("falhou", 10), suite("removido", 5)]}
        atual = {**base, "codigo": 1, "status": "falhou",
                 "suites": [suite("lento", 13), suite("rapido", 7), suite("ruido", 0.2),
                            {**suite("mudou", 20), "verificacoes": 11},
                            {**suite("falhou", 20), "status": "falhou"},
                            suite("novo", 5)]}
        resultado = runner.comparar_desempenho(base, atual)
        self.assertEqual(resultado["comparaveis"], 3)
        self.assertEqual(resultado["mais_lentas"], 1)
        self.assertEqual(resultado["mais_rapidas"], 1)
        self.assertEqual(resultado["estaveis"], 1)
        self.assertEqual({i["nome"]: i["classificacao"] for i in resultado["suites"]},
                         {"lento": "mais_lenta", "rapido": "mais_rapida", "ruido": "estavel"})
        self.assertEqual({i["nome"] for i in resultado["nao_comparaveis"]}, {"mudou", "falhou", "removido", "novo"})
        for invalido in ({**atual, "completo": False}, {**atual, "motor_versao": "4.8"},
                         {**atual, "projeto": str(PASTA_ESTADO.resolve() / "outro")}):
            with self.assertRaises(ValueError):
                runner.comparar_desempenho(base, invalido)

    def test_metricas_desempenho_separam_repeticoes_e_importacao(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        resumo = {"suites": [
            {"nome": "a", "segundos": 4.0, "tentativas": [{"segundos": 4.0}, {"segundos": 2.0}]},
            {"nome": "b", "segundos": 7.0},
            {"nome": "c", "status": "bloqueado"}],
            "importacao": {"segundos": 20.0}}
        metricas = runner.resumir_desempenho(resumo)
        self.assertEqual(metricas["segundos_suites"], 11)
        self.assertEqual(metricas["segundos_repeticoes"], 2)
        self.assertEqual(metricas["segundos_importacao"], 20)
        self.assertEqual(metricas["suites_medidas"], 2)
        self.assertEqual([s["nome"] for s in metricas["mais_lentas"]], ["b", "a"])

    def test_diagnostico_repeticoes_preserva_falha_original_e_nao_duplica_contagens(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        ok = {"codigo": 0, "texto": "PASS um\nCHECKS: 1 | FAILURES: 0", "timeout": False, "segundos": 0.01}
        fail = {"codigo": 1, "texto": "FAIL um\nCHECKS: 1 | FAILURES: 1", "timeout": False, "segundos": 0.02}
        infra = {"codigo": 1, "texto": "SCRIPT ERROR: erro", "timeout": False, "segundos": 0.03}
        timeout = {**ok, "timeout": True}
        bloqueado = {"codigo": 2, "texto": "DEPENDÊNCIA INDISPONÍVEL: fixture", "timeout": False, "segundos": 0.01}
        for respostas, classificacao, total in (
            ([fail, ok], "intermitente", 2),
            ([timeout], "infraestrutura", 1),
            ([bloqueado], "infraestrutura", 1),
            ([fail, fail, fail], "persistente", 3),
            ([fail, infra], "inconclusivo", 2),
            ([infra], "infraestrutura", 1),
            ([ok], "aprovado", 1),
        ):
            with self.subTest(classificacao=classificacao), tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
                root = Path(directory)
                (root / "tests").mkdir()
                (root / "tests/a_checks.gd").write_text("extends SceneTree", encoding="utf-8")
                tentativas = iter(respostas)
                logs = []
                def execute(command, cwd, limit, log):
                    if "--version" in command:
                        return {**ok, "texto": "4.7.2.stable"}
                    if "--import" in command:
                        return {**ok, "texto": ""}
                    logs.append(str(log))
                    return next(tentativas)
                with patch.object(runner, "executar_processo", side_effect=execute):
                    code, report = runner.executar_regressao(root, "fixture-godot.exe", repeticoes=2)
                item = report["suites"][0]
                self.assertEqual(item["diagnostico"], classificacao)
                self.assertEqual(len(item["tentativas"]), total)
                self.assertEqual(len(set(logs)), total)
                self.assertEqual(report["verificacoes"], 0 if respostas[0] in (infra, bloqueado) else 1)
                self.assertEqual(code, 0 if respostas[0] == ok else 2 if respostas[0] == bloqueado else 1)
                self.assertEqual(item["status"], {0: "aprovado", 1: "falhou", 2: "bloqueado"}[code])
                self.assertEqual(report["diagnosticos"][classificacao], 1)

    def test_diagnostico_real_godot_falha_depois_aprova(self):
        import tempfile
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Fixture retry"\n', encoding="utf-8")
            (root / "tests/flaky_checks.gd").write_text(
                'extends SceneTree\nfunc _initialize():\n'
                '\tvar marker = "res://output/validation/retry.txt"\n'
                '\tif FileAccess.file_exists(marker):\n'
                '\t\tprint("PASS: fixture")\n\t\tprint("CHECKS: 1 | FAILURES: 0")\n\t\tquit(0)\n'
                '\telse:\n\t\tvar file = FileAccess.open(marker, FileAccess.WRITE)\n'
                '\t\tfile.store_string("first attempt")\n\t\tfile.close()\n'
                '\t\tprint("FAIL: fixture")\n\t\tprint("CHECKS: 1 | FAILURES: 1")\n\t\tquit(1)\n',
                encoding="utf-8")
            code, report = runner.executar_regressao(root, MOTOR_GODOT, repeticoes=1)
            self.assertEqual(code, 1, report)
            item = report["suites"][0]
            self.assertEqual(item["diagnostico"], "intermitente", report)
            self.assertEqual([t["status"] for t in item["tentativas"]], ["falhou", "aprovado"])
            self.assertEqual(report["verificacoes"], 1)
            self.assertTrue(all(Path(t["log"]).is_file() for t in item["tentativas"]))
            self.assertFalse((root / "output").exists())

    def test_selecao_exata_executa_apenas_suites_solicitadas(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks", "cart_physics_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            executed = []
            def execute(command, cwd, limit, log):
                if "--script" in command:
                    executed.append(command[command.index("--script") + 1])
                    self.assertEqual(command[-2:], ["--", "--loaded"])
                texto = "4.7.2.stable" if "--version" in command else "" if "--import" in command else "PASS um\nCHECKS: 1 | FAILURES: 0"
                return {"codigo": 0, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", nomes=["cart_physics_checks_loaded"])
                self.assertEqual(code, 0)
                self.assertEqual(executed, ["res://tests/cart_physics_checks.gd"])
                self.assertEqual(report["escopo"], "seletivo")
                self.assertEqual(report["suites_descobertas"], 4)
                self.assertEqual(report["suites_total"], 1)
                self.assertEqual(report["suites"][0]["nome"], "cart_physics_checks_loaded")
                with self.assertRaises(ValueError):
                    runner.executar_regressao(root, "fixture-godot.exe", nomes=["a_checks", "nao_existe"])
                with self.assertRaises(ValueError):
                    runner.executar_regressao(root, "fixture-godot.exe", nomes=[])
                self.assertEqual(len(executed), 1)

    def test_reexecuta_falhas_e_bloqueios_sem_reaproveitar_aprovacoes(self):
        import json
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks", "c_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            anteriores = runner.descobrir_testes(root)
            for suite, status in zip(anteriores, ("aprovado", "falhou", "bloqueado")):
                suite["status"] = status
            origem = root / "summary.json"
            anterior = {"versao": 1, "projeto": str(root), "completo": True, "codigo": 1,
                        "status": "falhou", "suites": anteriores}
            origem.write_text(json.dumps(anterior), encoding="utf-8")
            def execute(command, cwd, limit, log):
                texto = "4.7.2.stable" if "--version" in command else "" if "--import" in command else "PASS um\nCHECKS: 1 | FAILURES: 0"
                return {"codigo": 0, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe", reexecutar=origem)
                self.assertEqual(code, 0)
                self.assertEqual(report["escopo"], "seletivo")
                self.assertEqual(report["relatorio_origem"], str(origem))
                self.assertEqual([s["nome"] for s in report["suites"]], ["b_checks", "c_checks"])
                self.assertEqual(report["verificacoes"], 2)
                self.assertEqual(json.loads(origem.read_text(encoding="utf-8")), anterior)
                anterior["completo"] = False
                origem.write_text(json.dumps(anterior), encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.executar_regressao(root, "fixture-godot.exe", reexecutar=origem)
                anterior["completo"] = True
                anterior["suites"][1]["script"] = "tests/antigo_checks.gd"
                origem.write_text(json.dumps(anterior), encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.executar_regressao(root, "fixture-godot.exe", reexecutar=origem)
                anterior["suites"][1]["script"] = "tests/b_checks.gd"
                for suite in anterior["suites"]:
                    suite["status"] = "aprovado"
                origem.write_text(json.dumps(anterior), encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.executar_regressao(root, "fixture-godot.exe", reexecutar=origem)

    def test_relatorio_parcial_preserva_progresso_apos_interrupcao(self):
        import json
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            for nome in ("a_checks", "b_checks"):
                (root / "tests" / (nome + ".gd")).write_text("extends SceneTree", encoding="utf-8")
            def execute(command, cwd, limit, log):
                if "--version" in command:
                    return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
                if "--import" in command:
                    return {"codigo": 0, "texto": "", "timeout": False, "segundos": 0.01}
                if "res://tests/a_checks.gd" in command:
                    return {"codigo": 0, "texto": "PASS um\nCHECKS: 1 | FAILURES: 0", "timeout": False, "segundos": 0.01}
                raise KeyboardInterrupt()
            with patch.object(runner, "executar_processo", side_effect=execute):
                with self.assertRaises(KeyboardInterrupt):
                    runner.executar_regressao(root, "fixture-godot.exe")
            reports = list((root / ".regression/results").glob("*/partial.json"))
            self.assertEqual(len(reports), 1)
            partial = json.loads(reports[0].read_text(encoding="utf-8"))
            self.assertFalse(partial["completo"])
            self.assertEqual(partial["status"], "em_andamento")
            self.assertIsNone(partial["codigo"])
            self.assertEqual(partial["fase"], "suites")
            self.assertEqual(partial["suite_atual"]["nome"], "b_checks")
            self.assertEqual(partial["suites_total"], 2)
            self.assertEqual(partial["suites_concluidas"], 1)
            self.assertEqual(partial["verificacoes_gameplay"], 1)
            self.assertEqual(partial["suites"][0]["nome"], "a_checks")
            self.assertFalse(reports[0].with_name("summary.json").exists())

    def test_relatorio_final_substitui_checkpoint_com_seguranca(self):
        import json
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tests/a_checks.gd").write_text("extends SceneTree", encoding="utf-8")
            def execute(command, cwd, limit, log):
                texto = "4.7.2.stable" if "--version" in command else "" if "--import" in command else "PASS um\nCHECKS: 1 | FAILURES: 0"
                return {"codigo": 0, "texto": texto, "timeout": False, "segundos": 0.01}
            with patch.object(runner, "executar_processo", side_effect=execute):
                code, report = runner.executar_regressao(root, "fixture-godot.exe")
            self.assertEqual(code, 0)
            final = Path(report["relatorio"])
            self.assertTrue(final.is_file())
            self.assertTrue(report["completo"])
            self.assertEqual(report["fase"], "finalizado")
            self.assertEqual(report["suites_concluidas"], 1)
            self.assertIsNone(report["suite_atual"])
            self.assertEqual(json.loads(final.read_text(encoding="utf-8")), report)
            self.assertFalse(final.with_name("partial.json").exists())
            self.assertFalse(list(final.parent.glob("*.tmp")))

    def test_json_nao_pode_ocultar_falha_emitida(self):
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        for texto in (
            'PASS um\nFAIL dois\nRESULT {"passed":["um"],"failed":[]}\n',
            'PASS um\nFAIL dois\nANIMATION RESULT {"failed":[]}\n',
            'PASS um\nRESULT {"failed":[]}\n',
            'PASS um\nRESULT {"passed":["um"],"failed":"erro"}\n',
        ):
            with self.subTest(texto=texto):
                self.assertEqual(runner.validar_saida(texto, 0, "json")["status"], "falhou")
        resultado = runner.validar_saida('PASS um\nFAIL dois\nRESULT {"passed":["um"],"failed":["dois"]}\n', 0, "json")
        self.assertEqual(resultado["falhas"], 1)
        self.assertTrue(resultado["conclusao_validada"])

    def test_importacao_falha_nao_executa_suites_godot(self):
        import tempfile
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        for codigo_importacao, texto_importacao, timeout in (
            (0, "ERROR: Failed loading resource", False),
            (1, "", False),
            (0, "", True),
        ):
            with self.subTest(codigo=codigo_importacao, timeout=timeout), tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as directory:
                root = Path(directory)
                (root / "tests").mkdir()
                (root / "tests/fixture_checks.gd").write_text("extends SceneTree", encoding="utf-8")
                def execute(command, cwd, limit, log):
                    if "--version" in command:
                        return {"codigo": 0, "texto": "4.7.2.stable", "timeout": False, "segundos": 0.01}
                    if "--import" in command:
                        return {"codigo": codigo_importacao, "texto": texto_importacao, "timeout": timeout, "segundos": 0.01}
                    self.fail("Godot nao deve executar suite apos importacao invalida")
                with patch.object(runner, "executar_processo", side_effect=execute):
                    code, report = runner.executar_regressao(root, "fixture-godot.exe")
                self.assertEqual(code, 1)
                self.assertEqual(report["suites"][0]["status"], "bloqueado")
                self.assertEqual(report["verificacoes_gameplay"], 0)
                self.assertEqual(report["importacao"]["timeout"], timeout)
                self.assertEqual(report["importacao"]["status"], "falhou")

    def test_subprocesso_real_tem_limite_e_dependencia_ausente(self):
        import sys
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertTrue(hasattr(runner, "executar_processo"), "Execução limitada ainda não implementada")
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            log = Path(pasta) / "processo.log"
            resultado = runner.executar_processo([sys.executable, "-c", "print('executado')"], pasta, 5, log)
            self.assertEqual(resultado["codigo"], 0)
            self.assertIn("executado", resultado["texto"])
            self.assertIn("executado", log.read_text(encoding="utf-8"))
            resultado = runner.executar_processo([sys.executable, "-c", "import time; time.sleep(10)"], pasta, 0.1, log)
            self.assertTrue(resultado["timeout"])
            self.assertEqual(resultado["codigo"], 1)
            resultado = runner.executar_processo([str(Path(pasta) / "ausente.exe")], pasta, 5, log)
            self.assertEqual(resultado["codigo"], 2)

    def test_copia_isola_relatorios_sem_copiar_historico(self):
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertTrue(hasattr(runner, "preparar_copia"), "Isolamento ainda não implementado")
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            origem, copia = Path(pasta)/"origem", Path(pasta)/"copia"
            (origem/"tests").mkdir(parents=True)
            (origem/"output/validation").mkdir(parents=True)
            (origem/"assets").mkdir()
            (origem/"project.godot").write_text("config_version=5\n", encoding="utf-8")
            (origem/"tests/exemplo_checks.gd").write_text("extends SceneTree", encoding="utf-8")
            (origem/"output/validation/checks.json").write_text("histórico", encoding="utf-8")
            (origem/"assets/original.blend").write_bytes(b"fonte")
            (origem/"assets/modelo.glb").write_bytes(b"modelo")
            runner.preparar_copia(origem, copia)
            self.assertTrue((copia/"assets/modelo.glb").is_file())
            self.assertFalse((copia/"assets/original.blend").exists())
            self.assertFalse((copia/"output/validation/checks.json").exists())
            (copia/"output/validation/checks.json").write_text("novo", encoding="utf-8")
            self.assertEqual((origem/"output/validation/checks.json").read_text(encoding="utf-8"), "histórico")
            self.assertTrue((copia/"tests/exemplo_checks.gd").is_file())

    def test_recorte_pesquisas(self):
        import tempfile
        spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            origem, copia = Path(pasta)/"origem", Path(pasta)/"copia"
            manter = {"tools/banco/importador.gd", "tools/banco/godot/converter.gd",
                      "scripts/vegetation_contact/leaf.gd", "dados/demo/project.godot"}
            excluir = {"tools/banco/demo/project.godot", "tools/banco/demo/cena.tscn",
                       "tools/viewer/browser-profile/cache.db", "scripts/outro/rascunho.gd",
                       "tools/.godot/cache"}
            for nome in manter | excluir:
                (origem/nome).parent.mkdir(parents=True, exist_ok=True)
                (origem/nome).write_bytes(b"x")
            runner.preparar_copia(origem, copia)
            self.assertEqual({p.relative_to(copia).as_posix() for p in copia.rglob("*") if p.is_file()}, manter)
            self.assertEqual(runner.estimar_copia(origem), {"arquivos": len(manter), "bytes": len(manter)})
            contrato = runner.json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8"))
            self.assertIn("scripts/vegetation_contact", contrato["watch"]["include"])

    def test_layout_portugues_e_descoberto_e_copiado(self):
        """Desde 2026-11-19 o projeto usa testes/, codigo/ e cenas/; o runner não pode ver só o layout antigo."""
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            origem, copia = Path(pasta)/"origem", Path(pasta)/"copia"
            for diretorio in ("testes", "codigo/sistema", "cenas"):
                (origem/diretorio).mkdir(parents=True)
            (origem/"testes/exemplo_checks.gd").write_text("extends SceneTree", encoding="utf-8")
            (origem/"codigo/sistema/campanha.gd").write_text("extends Node3D", encoding="utf-8")
            (origem/"cenas/campanha.tscn").write_text("[gd_scene]\n", encoding="utf-8")
            (origem/"tools").mkdir()
            (origem/"tools/importar_cena.gd").write_text("extends EditorScenePostImport", encoding="utf-8")
            (origem/"ferramentas").mkdir()
            (origem/"ferramentas/catalogo.py").write_text("RESULT = []\n", encoding="utf-8")
            (origem/"project.godot").write_text('config_version=5\nrun/main_scene="res://cenas/campanha.tscn"\n', encoding="utf-8")
            suites = runner.descobrir_testes(origem)
            self.assertEqual([suite["nome"] for suite in suites], ["exemplo_checks"],
                             "Suítes em testes/ precisam ser descobertas")
            runner.preparar_copia(origem, copia)
            self.assertTrue((copia/"codigo/sistema/campanha.gd").is_file(),
                            "O código do jogo precisa entrar na cópia isolada")
            self.assertTrue((copia/"cenas/campanha.tscn").is_file(),
                            "A cena principal precisa entrar na cópia isolada")
            self.assertTrue((copia/"testes/exemplo_checks.gd").is_file(),
                            "As suítes precisam entrar na cópia isolada")
            self.assertTrue((copia/"tools/importar_cena.gd").is_file(),
                            "tools/ precisa entrar na cópia: .import de asset referencia res://tools/, "
                            "e ERROR na importação reprova a regressão inteira")
            self.assertTrue((copia/"ferramentas/catalogo.py").is_file(),
                            "ferramentas/ precisa entrar na cópia para catálogo e capturas")

    def test_copia_exclui_blend_import_orfao(self):
        """A cópia exclui *.blend; sem excluir também *.blend.import ela levaria .import órfão."""
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            origem, copia = Path(pasta)/"origem", Path(pasta)/"copia"
            (origem/"assets/modelo").mkdir(parents=True)
            (origem/"assets/modelo/peca.blend").write_bytes(b"fonte blender")
            (origem/"assets/modelo/peca.blend.import").write_text("[remap]\n", encoding="utf-8")
            (origem/"assets/modelo/peca.glb").write_bytes(b"modelo")
            (origem/"assets/modelo/peca.glb.import").write_text("[remap]\n", encoding="utf-8")
            runner.preparar_copia(origem, copia)
            self.assertFalse((copia/"assets/modelo/peca.blend").exists())
            self.assertFalse((copia/"assets/modelo/peca.blend.import").exists(),
                             ".blend.import sem o .blend de origem é órfão e confunde a importação headless")
            self.assertTrue((copia/"assets/modelo/peca.glb").is_file())
            self.assertTrue((copia/"assets/modelo/peca.glb.import").is_file(),
                            ".import de recurso presente precisa ser copiado")

    def test_regressao_real_godot_preserva_origem_e_nao_mascara_erro(self):
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertTrue(hasattr(runner, "executar_regressao"), "Fluxo completo ainda não implementado")
        motor = MOTOR_GODOT
        self.assertTrue(Path(motor).is_file(), "Godot local necessário para o teste de integração do runner")
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            origem = Path(pasta)
            (origem/"tests").mkdir()
            (origem/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Fixture do runner"\n', encoding="utf-8")
            (origem/"tests/bom_checks.gd").write_text('extends SceneTree\nfunc _initialize():\n\tprint("PASS: fixture")\n\tprint("CHECKS: 1 | FAILURES: 0")\n\tquit(0)\n', encoding="utf-8")
            codigo, resumo = runner.executar_regressao(origem, motor)
            self.assertEqual(codigo, 0, resumo)
            self.assertEqual(resumo["verificacoes"], 1)
            self.assertFalse((origem/".godot").exists())
            (origem/"tests/erro_checks.gd").write_text('extends SceneTree\nfunc _initialize():\n\tpush_error("erro proposital da fixture")\n\tprint("PASS: fixture")\n\tprint("CHECKS: 1 | FAILURES: 0")\n\tquit(0)\n', encoding="utf-8")
            codigo, resumo = runner.executar_regressao(origem, motor)
            self.assertEqual(codigo, 1, resumo)
            self.assertEqual(len(resumo["suites"]), 2)
            self.assertEqual([s["status"] for s in resumo["suites"]], ["aprovado", "falhou"], resumo)
            self.assertEqual((origem/"project.godot").read_text(encoding="utf-8"), 'config_version=5\n[application]\nconfig/name="Fixture do runner"\n')
            codigo, resumo = runner.executar_regressao(origem, str(origem/"ausente.exe"))
            self.assertEqual(codigo, 2)

    def test_testes_blender_sao_descobertos_e_bloqueio_e_explicito(self):
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            raiz = Path(pasta)
            (raiz/"tests").mkdir()
            (raiz/"tests/modelo_checks.py").write_text("import bpy", encoding="utf-8")
            suites = runner.descobrir_testes(raiz)
            self.assertEqual(len(suites), 1, "Teste Blender não pode ser ignorado silenciosamente")
            self.assertEqual(suites[0]["tipo"], "recursos")
            (raiz/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Fixture Blender"\n', encoding="utf-8")
            motor = MOTOR_GODOT
            codigo, resumo = runner.executar_regressao(raiz, motor, blender=str(raiz/"ausente.exe"))
            self.assertEqual(codigo, 2, resumo)
            self.assertEqual(resumo["suites"][0]["status"], "bloqueado")
            self.assertEqual(resumo["verificacoes_gameplay"], 0)

    def test_cli_retorna_bloqueio_e_relatorio_com_motor_ausente(self):
        import json
        import shutil
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            raiz = Path(pasta)
            (raiz/".regression").mkdir()
            (raiz/"tests").mkdir()
            (raiz/"tests/exemplo_checks.gd").write_text("extends SceneTree", encoding="utf-8")
            shutil.copy2(Path(__file__).with_name("run.py"), raiz/".regression/run.py")
            processo = subprocess.run([sys.executable, str(raiz/".regression/run.py"), "--godot", str(raiz/"ausente.exe")], capture_output=True, text=True, timeout=20)
            self.assertEqual(processo.returncode, 2, processo.stdout + processo.stderr)
            relatorios = list((raiz/".regression/results").glob("*/summary.json"))
            self.assertEqual(len(relatorios), 1)
            self.assertEqual(json.loads(relatorios[0].read_text(encoding="utf-8"))["codigo"], 2)

    def test_metricas_de_erro_de_distancia_nao_sao_erros_do_motor(self):
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        for metrica in ["MAX PHYSICAL GRIP ERROR: 0.2", "GRIP ERROR: 0.00001 HAND SPAN: 1.4"]:
            resultado = runner.validar_saida(metrica + "\nPASS: cenário\nCHECKS: 1 | FAILURES: 0\n", 0, "checks")
            self.assertEqual(resultado["status"], "aprovado", resultado)

    def test_protocolo_real_do_modelo_de_saco_e_classificacao_recursos(self):
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertEqual(runner.validar_saida("CEMENT SACK GODOT: meshes=3 | failures=0\n", 0, "cement")["status"], "aprovado")
        for texto in ["CEMENT SACK GODOT: meshes=0 | failures=0", "CEMENT SACK GODOT: meshes=3 | failures=1", ""]:
            self.assertEqual(runner.validar_saida(texto, 0, "cement")["status"], "falhou")
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            raiz = Path(pasta)
            (raiz/"tests").mkdir()
            (raiz/"tests/cement_sack_godot_checks.gd").write_text('print("CEMENT SACK GODOT: meshes=")', encoding="utf-8")
            suite = runner.descobrir_testes(raiz)[0]
            self.assertEqual(suite["tipo"], "recursos")
            self.assertEqual(suite["protocolo"], "cement")

    def test_blender_isola_argv_antes_do_unittest(self):
        import subprocess
        import sys
        import tempfile
        caminho = Path(__file__).with_name("run.py")
        spec = importlib.util.spec_from_file_location("runner", caminho)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertTrue(hasattr(runner, "comando_blender"), "Bootstrap de unittest Blender ainda ausente")
        with tempfile.TemporaryDirectory(dir=PASTA_ESTADO) as pasta:
            script = Path(pasta)/"modelo_checks.py"
            script.write_text('import sys, unittest\nclass Exemplo(unittest.TestCase):\n def test_argv(self): self.assertEqual(sys.argv, [__file__])\nif __name__ == "__main__": unittest.main()\n', encoding="utf-8")
            comando = runner.comando_blender("blender.exe", str(script))
            self.assertIn("--factory-startup", comando)
            self.assertIn("--python-exit-code", comando)
            expressao = comando[comando.index("--python-expr") + 1]
            processo = subprocess.run([sys.executable, "-c", expressao, "--background", "--factory-startup"], capture_output=True, text=True, timeout=10)
            self.assertEqual(processo.returncode, 0, processo.stderr)
            self.assertIn("Ran 1 test", processo.stderr)

    def test_infraestrutura_retorna_dois_sem_motor(self):
        import os
        import subprocess
        import sys
        processo = subprocess.run([sys.executable, str(Path(__file__).resolve()), "TesteValidacao.test_marcador_e_contagem_reais_sao_obrigatorios"],
                                  env={**os.environ, "GODOT_EXE": str(PASTA_ESTADO/"godot-ausente.exe")},
                                  capture_output=True, text=True, timeout=30)
        self.assertEqual(processo.returncode, 2, processo.stdout + processo.stderr)
        self.assertIn("BLOQUEADO", processo.stdout)


if __name__ == "__main__":
    if not Path(MOTOR_GODOT).is_file():
        print("BLOQUEADO: Godot necessário para integração do runner; configure GODOT_EXE.")
        raise SystemExit(2)
    unittest.main(verbosity=2)
