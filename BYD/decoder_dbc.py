import re
import cantools

# Carrega o arquivo DBC (Database CAN). 
# O DBC contém a descrição das mensagens CAN: 
# IDs, sinais, escalas, offsets, unidades, etc.

db = cantools.database.load_file("byd.dbc")

# Expressão regular para capturar linhas do log CAN no formato:
#   (1749229096.601864)  can0  74B   [8]  05 62 01 01 63 00 AA AA
# A regex pega o ID da mensagem (3 caracteres hexadecimais)
# e os 8 bytes de payload em formato hexadecimal.
LINE_RE = re.compile(
    r'([0-9A-Fa-f]{3})\s+\[8\]\s+((?:[0-9A-Fa-f]{2}\s+){7}[0-9A-Fa-f]{2})'
)

def extract_id_data(line):
    """
    Extrai o ID da mensagem CAN e os 8 bytes brutos (raw bytes) a partir de uma linha do log.
    Retorna (msg_id, raw_bytes) ou None se a linha não casar com o padrão esperado.
    """
    m = LINE_RE.search(line)
    if not m:
        return None
    msg_id = int(m.group(1), 16)              # Converte o ID hexadecimal para inteiro
    raw_bytes = bytes.fromhex(m.group(2))     # Converte os 8 bytes de string para formato binário
    return msg_id, raw_bytes


def decode_message(line):
    """
    Decodifica uma linha do log CAN usando o DBC.
    - Extrai ID e bytes
    - Usa o DBC para traduzir os sinais dessa mensagem
    - Retorna uma lista de dicionários, um para cada sinal decodificado
    """
    res = extract_id_data(line)
    if not res:
        return None
    msg_id, raw_bytes = res
    try:
        # Decodifica a mensagem com base no DBC
        decoded_dict = db.decode_message(msg_id, raw_bytes)

        # Lista para armazenar os sinais decodificados
        signals = []
        msg = db.get_message_by_frame_id(msg_id)  # Recupera a definição completa da mensagem no DBC

        for sig in msg.signals:
            value = decoded_dict.get(sig.name)  # Valor decodificado do sinal
            # "SUB": aqui é calculado como o byte inicial (start bit / 8)
            # usado como aproximação de um "sub-identificador".
            sub = f"{(sig.start // 8):02X}"

            signals.append({
                "ECU": msg.name.split("_")[0] if "_" in msg.name else msg.name,  # Nome do módulo/ECU
                "PID": f"{msg.frame_id:04X}",  # ID da mensagem em hexadecimal (com 4 dígitos)
                "SUB": sub,                   # Byte inicial do sinal
                "SINAL": sig.name,            # Nome do sinal (do DBC)
                "RAW_BYTES": " ".join([f"{b:02X}" for b in raw_bytes]),  # Payload em hex
                "VALOR": value                # Valor decodificado do sinal
            })
        return signals

    except Exception as e:
        # Caso não consiga decodificar, retorna um "ERRO" com informações brutas
        return [{
            "ECU": hex(msg_id),
            "PID": "",
            "SUB": "",
            "SINAL": "ERRO",
            "RAW_BYTES": raw_bytes.hex(" ").upper(),
            "VALOR": str(e)
        }]


def process_log_file(filepath):
    """
    Lê um arquivo de log CAN linha por linha e processa todas as mensagens,
    acumulando os sinais decodificados.
    Retorna uma lista com todos os sinais.
    """
    all_signals = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            res = decode_message(line.strip())
            if res:
                all_signals.extend(res)
    return all_signals


def save_decoded(decoded, outpath):
    """
    Salva os sinais decodificados em um arquivo de texto formatado.
    Inclui cabeçalho e linhas separadas por "----".
    """
    with open(outpath, "w", encoding="utf-8") as f:
        f.write("ECU | PID | SUB | SINAL | RAW_BYTES | VALOR\n")
        f.write("-"*100 + "\n")
        for d in decoded:
            # Se o valor for float, imprime com 2 casas decimais, senão imprime como string normal
            val = f"{d['VALOR']:.2f}" if isinstance(d['VALOR'], float) else str(d['VALOR'])
            f.write(
                f"{d['ECU']} | {d['PID']} | {d['SUB']} | {d['SINAL']} | {d['RAW_BYTES']} | {val}\n"
            )
            f.write("-"*100 + "\n")
    return outpath


if __name__ == "__main__":
    # Caminho para o arquivo de log de entrada
    logfile = "canteste.log"
    # Caminho para o arquivo de saída com as mensagens decodificadas
    out = "decodedteste.txt"

    # Processa o log (decodificação)
    decoded = process_log_file(logfile)

    # Salva os resultados
    save_decoded(decoded, out)

    print(f"Decodificação concluída. Resultado salvo em: {out}")
