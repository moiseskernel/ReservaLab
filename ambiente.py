"""Instalação e servidor de demonstração, exclusivos do projeto local."""
import http.client
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
import webbrowser

RAIZ = Path(__file__).resolve().parent
LOCAL = RAIZ / ".local"
ESTADO = LOCAL / "servidor.json"
ENDERECO = ("127.0.0.1", 8000)
URL = "http://127.0.0.1:8000/"


def confirmar(texto):
    return input(texto + " [s/N] ").strip().lower() in ("s", "sim")


def instalar():
    arquivo = RAIZ / ".env"
    if not arquivo.exists():
        modelo = (RAIZ / ".env.example").read_text(encoding="utf8")
        with arquivo.open("x", encoding="utf8") as saida:
            saida.write(modelo.replace("SECRET_KEY=", "SECRET_KEY=" + secrets.token_urlsafe(64), 1))
        raise SystemExit("Arquivo .env criado. Configure o MySQL exclusivo conforme o README e execute novamente.")
    preparar()
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    call_command("check")
    executor = MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        call_command("migrate", plan=True)
        if not confirmar(f"Aplicar as migrações na base local {connection.settings_dict['NAME']}?"):
            raise SystemExit("Migrações pendentes. A instalação ainda não terminou.")
        call_command("migrate", interactive=False)
    call_command("migrate", check_unapplied=True, interactive=False)
    if settings.DEMONSTRACAO and confirmar("Carregar exemplos fictícios nesta base de demonstração?"):
        call_command("demonstracao")


def preparar():
    if not (RAIZ / ".env").is_file():
        raise SystemExit("Falta o arquivo .env. Execute Instalar_ReservaLab.bat.")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    django.setup()
    from django.db import connection

    banco = connection.settings_dict
    if banco["HOST"] != "127.0.0.1" or banco["NAME"] != "reservalab" or banco["USER"].lower() == "root":
        raise SystemExit("Use a base local reservalab e uma conta exclusiva sem privilégios administrativos.")
    try:
        connection.ensure_connection()
    except Exception:
        raise SystemExit("Confira o MySQL local e a porta e credenciais em .env. Consulte o README.") from None


def ciclo(parada):
    from django.db import close_old_connections, connections
    from reservas.eventos import entregar_pendentes
    from reservas.prazos import reconciliar
    while not parada.is_set():
        try:
            close_old_connections()
            reconciliar()
            entregar_pendentes()
        except Exception as erro:
            print("Falha ao atualizar prazos. Nova tentativa em 30 s.", type(erro).__name__, flush=True)
        finally:
            connections.close_all()
        parada.wait(30)


def servir(identificador):
    preparar()
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.servers.basehttp import ThreadedWSGIServer, WSGIRequestHandler
    from django.core.wsgi import get_wsgi_application
    from django.db.migrations.executor import MigrationExecutor
    from django.db import connection

    executor = MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        raise SystemExit("Existem migrações pendentes. Execute o instalador.")
    # Somente o processo que conseguiu abrir a porta publica sua identificação.
    with ThreadedWSGIServer(ENDERECO, WSGIRequestHandler, allow_reuse_address=False) as servidor:
        servidor.set_app(StaticFilesHandler(get_wsgi_application()))
        servidor.timeout = 0.4
        pid = os.getpid()
        sinal = LOCAL / f"parar-{pid}-{identificador}.tmp"
        temporario = LOCAL / f"inicio-{identificador}.tmp"
        temporario.write_text(json.dumps({"pid": pid, "id": identificador}), encoding="utf8")
        temporario.replace(ESTADO)
        parada = threading.Event()
        tarefa = threading.Thread(target=ciclo, args=(parada,), daemon=True)
        tarefa.start()
        try:
            while not sinal.exists():
                servidor.handle_request()
        finally:
            parada.set()
            tarefa.join(timeout=5)
            sinal.unlink(missing_ok=True)
            ESTADO.unlink(missing_ok=True)


def pronto():
    conexao = http.client.HTTPConnection(*ENDERECO, timeout=2)
    try:
        conexao.request("GET", "/")
        resposta = conexao.getresponse()
        return resposta.status == 200 and b"ReservaLab" in resposta.read()
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conexao.close()


def iniciar():
    identificador = secrets.token_hex(16)
    with (LOCAL / "servidor.log").open("ab") as log:
        processo = subprocess.Popen(
            [sys.executable, str(RAIZ / "ambiente.py"), "servir", identificador],
            cwd=RAIZ, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    for _ in range(120):
        if processo.poll() is not None:
            raise SystemExit("Confira se a porta 8000 está livre e se o MySQL está ativo. Consulte .local/servidor.log.")
        if ESTADO.exists():
            estado = json.loads(ESTADO.read_text(encoding="utf8"))
            # O redirecionador do venv no Windows pode criar outro PID para o Python real.
            # O identificador de uso único liga o processo iniciado ao servidor que abriu a porta.
            if estado["id"] == identificador and estado["pid"] > 0 and pronto():
                print("ReservaLab disponível em", URL)
                if not os.getenv("RESERVALAB_AUTOMATICO"):
                    webbrowser.open(URL)
                return
        time.sleep(0.25)
    raise SystemExit("Servidor sem resposta. Consulte .local/servidor.log e use Encerrar_ReservaLab.bat.")


def encerrar():
    if not ESTADO.is_file():
        print("Nenhum servidor iniciado por este script.")
        return
    estado = json.loads(ESTADO.read_text(encoding="utf8"))
    pid, identificador = estado["pid"], estado["id"]
    if type(pid) is not int or pid < 1 or len(identificador) != 32 or any(
        c not in "0123456789abcdef" for c in identificador
    ):
        raise SystemExit("Identificação inválida. Nenhum processo alterado.")
    # Só a instância que conhece este PID e este identificador atende ao pedido.
    sinal = LOCAL / f"parar-{pid}-{identificador}.tmp"
    sinal.touch()
    for _ in range(100):
        if not ESTADO.exists() and not sinal.exists():
            print("ReservaLab encerrado. O MySQL permanece disponível.")
            return
        time.sleep(0.1)
    raise SystemExit("O servidor identificado não respondeu. Nenhum processo foi encerrado à força.")


if __name__ == "__main__":
    os.chdir(RAIZ)
    LOCAL.mkdir(exist_ok=True)
    if len(sys.argv) == 3 and sys.argv[1] == "servir":
        servir(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] in ("instalar", "iniciar", "encerrar"):
        comandos = {"instalar": instalar, "iniciar": iniciar, "encerrar": encerrar}
        comandos[sys.argv[1]]()
    else:
        raise SystemExit("Execute um dos três arquivos .bat do ReservaLab.")
