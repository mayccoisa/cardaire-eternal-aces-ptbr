"""Aplica somente as alterações de texto à cópia local do Cardaire."""
from argparse import ArgumentParser
from hashlib import md5, sha256
from pathlib import Path
import json
import os
import re
import shutil
import struct
from tempfile import NamedTemporaryFile


MANIFESTO = Path(__file__).with_name("pt-br.json")
HEADER = struct.Struct("<4s5I2Q")
ITEM = struct.Struct("<QQ16sI")
U32 = struct.Struct("<I")
VIRGULAS = re.compile(r'"(?:[^"\\]|\\.)*"|,(?=\s*[}\]])', re.DOTALL)


def hash_arquivo(caminho):
    with caminho.open("rb") as arquivo:
        resumo = sha256()
        while bloco := arquivo.read(1024 * 1024):
            resumo.update(bloco)
    return resumo.hexdigest()


def abrir_indice(arquivo):
    magic, formato, major, minor, patch, flags, base, indice = HEADER.unpack(arquivo.read(HEADER.size))
    if (magic, formato, major, minor, patch, flags) != (b"GDPC", 3, 4, 5, 1, 2):
        raise ValueError("Formato de pacote incompatível.")
    arquivo.seek(indice)
    total, = U32.unpack(arquivo.read(4))
    recursos = {}
    for _ in range(total):
        comprimento, = U32.unpack(arquivo.read(4))
        nome = arquivo.read(comprimento)
        recursos[nome.rstrip(b"\0").decode()] = (nome, *ITEM.unpack(arquivo.read(ITEM.size)))
    if len(recursos) != total:
        raise ValueError("Índice do jogo inválido.")
    return base, indice, recursos


def descompactar_gdc(dados):
    if dados[:4] != b"GDSC":
        raise ValueError("Script compilado inválido.")
    tamanho, = U32.unpack_from(dados, 8)
    if not tamanho:
        return dados[12:]
    try:
        from compression import zstd
    except ImportError:
        try:
            from zstandard import ZstdDecompressor
        except ImportError as erro:
            raise ValueError("Abra o instalador com Python 3.14 ou mais recente.") from erro
        conteudo = ZstdDecompressor().decompress(dados[12:], max_output_size=tamanho)
    else:
        conteudo = zstd.decompress(dados[12:])
    if len(conteudo) != tamanho:
        raise ValueError("Não foi possível descompactar o script.")
    return conteudo


def aplicar_recurso(nome, dados, trocas):
    if nome.endswith(".json"):
        json_tolerante = VIRGULAS.sub(lambda token: "" if token[0] == "," else token[0], dados.decode("utf-8-sig"))
        documento = json.loads(json_tolerante)
        for indice, campo, texto in trocas:
            entrada = documento["dialogs"][indice]
            if campo == "text":
                entrada[campo] = texto
            elif type(campo) is int and campo >= 0 and entrada["name"] in ("set_objective", "show_choice"):
                entrada["parameters"][campo] = texto
            else:
                raise ValueError("Entrada de diálogo fora do formato esperado.")
        return (json.dumps(documento, ensure_ascii=False, indent=2) + "\n").encode()
    script = nome.endswith(".gdc")
    if not script and not nome.endswith((".res", ".scn")):
        raise ValueError("Tipo de recurso fora do escopo do patch.")
    corpo = descompactar_gdc(dados) if script else dados
    resultado = bytearray()
    cursor = 0
    for inicio, fim, texto in sorted(trocas):
        if not cursor <= inicio < fim <= len(corpo):
            raise ValueError("Posição de texto inválida.")
        valor = texto.encode()
        if script:
            resultado.extend(corpo[cursor:inicio])
            resultado.extend(struct.pack("<II", 4, len(valor)))
            resultado.extend(valor)
            resultado.extend(b"\0" * (-len(valor) % 4))
        else:
            resultado.extend(corpo[cursor:inicio])
            resultado.extend(struct.pack("<II", 5, len(valor) + 1))
            resultado.extend(valor + b"\0")
        cursor = fim
    resultado.extend(corpo[cursor:])
    return dados[:8] + b"\0" * 4 + bytes(resultado) if script else bytes(resultado)


def montar_pacote(original, saida, manifesto):
    with original.open("rb") as fonte:
        base, indice, entradas = abrir_indice(fonte)
        alteracoes = manifesto["recursos"]
        if not alteracoes.keys() <= entradas.keys():
            raise ValueError("O pacote não contém todos os recursos desta tradução.")
        fonte.seek(0)
        restante = indice
        while restante:
            bloco = fonte.read(min(restante, 8 * 1024 * 1024))
            if not bloco:
                raise EOFError("O pacote terminou antes do índice.")
            saida.write(bloco)
            restante -= len(bloco)
        for nome, (hash_origem, hash_destino, trocas) in alteracoes.items():
            bruto, inicio, tamanho, _, flags = entradas[nome]
            if flags or base + inicio + tamanho > indice:
                raise ValueError(f"Recurso fora da área esperada: {nome}")
            fonte.seek(base + inicio)
            dados = fonte.read(tamanho)
            if sha256(dados).hexdigest() != hash_origem:
                raise ValueError(f"Recurso incompatível: {nome}")
            traduzido = aplicar_recurso(nome, dados, trocas)
            if sha256(traduzido).hexdigest() != hash_destino:
                raise ValueError(f"A verificação da tradução falhou: {nome}")
            saida.write(b"\0" * (-(saida.tell() - base) % 16))
            entradas[nome] = (bruto, saida.tell() - base, len(traduzido), md5(traduzido).digest(), flags)
            saida.write(traduzido)
        novo_indice = saida.tell()
        saida.write(U32.pack(len(entradas)))
        for bruto, *metadados in entradas.values():
            saida.write(U32.pack(len(bruto)))
            saida.write(bruto)
            saida.write(ITEM.pack(*metadados))
        saida.seek(32)
        saida.write(struct.pack("<Q", novo_indice))


def instalar(pasta):
    pasta = pasta.resolve()
    original = pasta / "Cardaire.pck"
    backup = pasta / "Cardaire.pck.backup-ptbr"
    if not original.is_file() or not (pasta / "Cardaire.exe").is_file():
        raise ValueError("Selecione a pasta que contém Cardaire.exe e Cardaire.pck.")
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    if manifesto.get("versao") != 1:
        raise ValueError("Versão do catálogo incompatível com este instalador.")
    esperado = manifesto["sha256_pacote_original"]
    if hash_arquivo(original) != esperado:
        raise ValueError(
            f"Cardaire.pck diferente do pacote original da build {manifesto['build']}. "
            "A instalação foi preservada."
        )
    if backup.exists() and hash_arquivo(backup) != esperado:
        raise ValueError(f"Já existe um backup diferente em {backup.name}.")
    temporario = None
    backup_temporario = None
    try:
        with NamedTemporaryFile(mode="wb", dir=pasta, delete=False) as arquivo:
            temporario = Path(arquivo.name)
            montar_pacote(original, arquivo, manifesto)
        if hash_arquivo(original) != esperado:
            raise ValueError("O pacote do jogo mudou durante a instalação.")
        if not backup.exists():
            with NamedTemporaryFile(mode="wb", dir=pasta, delete=False) as copia, original.open("rb") as raiz:
                backup_temporario = Path(copia.name)
                shutil.copyfileobj(raiz, copia)
            if hash_arquivo(backup_temporario) != esperado:
                raise ValueError("A cópia do backup divergiu do original.")
            if os.name == "nt":
                os.rename(backup_temporario, backup)
            else:
                os.link(backup_temporario, backup)
        os.replace(temporario, original)
    finally:
        for arquivo in (temporario, backup_temporario):
            if arquivo is not None:
                arquivo.unlink(missing_ok=True)
    return backup


def interface():
    from tkinter import Tk, filedialog, messagebox

    janela = Tk()
    janela.withdraw()
    try:
        pasta = filedialog.askdirectory(title="Selecione a pasta do Cardaire")
        if not pasta:
            return 0
        try:
            backup = instalar(Path(pasta))
        except (OSError, ValueError) as erro:
            messagebox.showerror("Tradução PT-BR", str(erro))
            return 1
        messagebox.showinfo("Tradução PT-BR instalada", f"Abra o Cardaire. Backup original salvo como {backup.name}.")
        return 0
    finally:
        janela.destroy()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pasta", nargs="?", type=Path, help="pasta de instalação do jogo")
    args = parser.parse_args()
    if args.pasta is None:
        return interface()
    try:
        backup = instalar(args.pasta)
    except (OSError, ValueError) as erro:
        parser.exit(1, f"{erro}\n")
    print(f"Tradução instalada. Backup: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
