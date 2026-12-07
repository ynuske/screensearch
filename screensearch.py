import os
import shutil
import subprocess
import tempfile
import time
import webbrowser
from urllib.parse import quote

import requests

LENS_UPLOAD_URL = "https://lens.google.com/uploadbyurl?url={}"
LENS_HOME_URL = "https://lens.google.com/"
TIMEOUT_UPLOAD = 30
TENTATIVAS_POR_SERVICO = 2

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
    )
}

ESTILO_SLURP = ["-b", "#89b4fa22", "-c", "#cba6f7ff", "-s", "#00000044", "-w", "2"]



def capturar_tela(caminho_saida):
    try:
        slurp = subprocess.run(
            ["slurp", *ESTILO_SLURP],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        print("Erro: 'slurp' não está instalado.")
        return False

    if slurp.returncode != 0:
        print("Captura de tela cancelada.")
        return False

    regiao = slurp.stdout.strip()

    try:
        grim = subprocess.run(["grim", "-g", regiao, caminho_saida])
    except FileNotFoundError:
        print("Erro: 'grim' não está instalado.")
        return False

    if grim.returncode != 0:
        print("Erro ao capturar a tela com o grim.")
        return False

    return True



def _validar_url(texto, servico):
    url = texto.strip()
    if url.startswith("https://"):
        return url
    raise ValueError(f"Resposta inesperada do {servico}: {url[:200]}")


def enviar_para_litterbox(caminho_imagem):
    with open(caminho_imagem, "rb") as arquivo:
        resposta = requests.post(
            "https://litterbox.catbox.moe/resources/internals/api.php",
            data={"reqtype": "fileupload", "time": "1h"},
            files={"fileToUpload": ("capture.png", arquivo, "image/png")},
            headers=HEADERS,
            timeout=TIMEOUT_UPLOAD,
        )
    resposta.raise_for_status()
    return _validar_url(resposta.text, "Litterbox")


def enviar_para_catbox(caminho_imagem):
    with open(caminho_imagem, "rb") as arquivo:
        resposta = requests.post(
            "https://catbox.moe/user/api.php",
            data={"reqtype": "fileupload"},
            files={"fileToUpload": ("capture.png", arquivo, "image/png")},
            headers=HEADERS,
            timeout=TIMEOUT_UPLOAD,
        )
    resposta.raise_for_status()
    return _validar_url(resposta.text, "Catbox")


def enviar_para_tmpfiles(caminho_imagem):
    with open(caminho_imagem, "rb") as arquivo:
        resposta = requests.post(
            "https://tmpfiles.org/api/v1/upload",
            files={"file": ("capture.png", arquivo, "image/png")},
            headers=HEADERS,
            timeout=TIMEOUT_UPLOAD,
        )
    resposta.raise_for_status()
    dados = resposta.json()
    url = dados.get("data", {}).get("url", "")
    # A URL devolvida é uma página; o link direto usa /dl/
    url = url.replace("http://", "https://", 1).replace(
        "tmpfiles.org/", "tmpfiles.org/dl/", 1
    )
    return _validar_url(url, "tmpfiles.org")


def enviar_para_uguu(caminho_imagem):
    with open(caminho_imagem, "rb") as arquivo:
        resposta = requests.post(
            "https://uguu.se/upload",
            files={"files[]": ("capture.png", arquivo, "image/png")},
            headers=HEADERS,
            timeout=TIMEOUT_UPLOAD,
        )
    resposta.raise_for_status()
    dados = resposta.json()

    if dados.get("success") and dados.get("files"):
        return _validar_url(dados["files"][0].get("url", ""), "Uguu")

    raise ValueError(f"Resposta inesperada do Uguu: {dados}")


def enviar_para_0x0(caminho_imagem):
    with open(caminho_imagem, "rb") as arquivo:
        resposta = requests.post(
            "https://0x0.st",
            files={"file": ("capture.png", arquivo, "image/png")},
            headers=HEADERS,
            timeout=TIMEOUT_UPLOAD,
        )
    resposta.raise_for_status()
    return _validar_url(resposta.text, "0x0.st")


SERVICOS = (
    ("Litterbox", enviar_para_litterbox),
    ("Catbox", enviar_para_catbox),
    ("tmpfiles.org", enviar_para_tmpfiles),
    ("Uguu", enviar_para_uguu),
    ("0x0.st", enviar_para_0x0),
)


def enviar_imagem(caminho_imagem):
    print("A enviar imagem para alojamento temporário...")

    for nome_servico, funcao_upload in SERVICOS:
        for tentativa in range(1, TENTATIVAS_POR_SERVICO + 1):
            try:
                url_publica = funcao_upload(caminho_imagem)
                print(f"Upload concluído via {nome_servico}: {url_publica}")
                return url_publica
            except Exception as erro:
                print(f"Falha no {nome_servico} (tentativa {tentativa}): {erro}")
                if tentativa < TENTATIVAS_POR_SERVICO:
                    time.sleep(1.5)

    return None





def copiar_para_clipboard(caminho_imagem):
    if not shutil.which("wl-copy"):
        print("Erro: 'wl-copy' (wl-clipboard) não está instalado.")
        return False

    with open(caminho_imagem, "rb") as arquivo:
        resultado = subprocess.run(["wl-copy", "--type", "image/png"], stdin=arquivo)
    return resultado.returncode == 0


def fallback_clipboard(caminho_imagem):
    if not copiar_para_clipboard(caminho_imagem):
        print("Não foi possível copiar a imagem para o clipboard.")
        return

    print("Imagem copiada! Cole (Ctrl+V) na página do Google Lens.")
    if shutil.which("notify-send"):
        subprocess.run(
            ["notify-send", "Google Lens", "Imagem copiada. Pressione Ctrl+V na página."]
        )
    webbrowser.open(LENS_HOME_URL)


# ----------------------------------------------------------------------------
def buscar_no_google_lens(caminho_imagem):
    url_publica = enviar_imagem(caminho_imagem)

    if not url_publica:
        print("Todos os serviços de upload falharam. Usando o clipboard como alternativa...")
        fallback_clipboard(caminho_imagem)
        return

    url_lens = LENS_UPLOAD_URL.format(quote(url_publica, safe=""))
    print("A abrir resultados no navegador...")
    webbrowser.open(url_lens)


def main():
    fd, caminho_temp = tempfile.mkstemp(suffix=".png")
    os.close(fd)

    try:
        if capturar_tela(caminho_temp):
            buscar_no_google_lens(caminho_temp)
    finally:
        if os.path.exists(caminho_temp):
            os.remove(caminho_temp)


if __name__ == "__main__":
    main()