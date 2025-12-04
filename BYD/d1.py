import re
import cantools

# Carrega o DBC
db = cantools.database.load_file("byd.dbc", strict=False)


# Mostra todas as mensagens carregadas
print("Mensagens carregadas no DBC:")
for msg in db.messages:
    print(f"{msg.name} - ID: {hex(msg.frame_id)}")

# Regex flexível para capturar qualquer ID hexadecimal e payload (1 a 8 bytes)
LINE_RE = re.compile(
    r'([0-9A-Fa-f]+)\s+\[(\d+)\]\s+((?:[0-9A-Fa-f]{2}\s+){0,7}[0-9A-Fa-f]{2})'
)

def extract_id_data(line):
    """
    Extrai o ID da mensagem CAN e o payload.
    Funciona para qualquer tamanho de mensagem (1 a 8 bytes) e IDs extended.
    """
    m = LINE_RE.search(line)
    if not m:
        return None
    pid_hex = m.group(1)
    msg_id = int(pid_hex, 16)
    length = int(m.group(2))
    raw_bytes = bytes.fromhex(m.group(3))
    # Ajusta caso o payload seja menor que o indicado
    if len(raw_bytes) != length:
        raw_bytes = raw_bytes.ljust(length, b'\x00')
    return msg_id, raw_bytes

def decode_message(line):
    res = extract_id_data(line)
    if not res:
        return None
    msg_id, raw_bytes = res

    try:
        decoded_dict = db.decode_message(msg_id, raw_bytes, decode_choices=True)
        msg = db.get_message_by_frame_id(msg_id, strict=False)

        signals = []
        for sig in msg.signals:
            value = decoded_dict.get(sig.name)
            sub = f"{(sig.start // 8):02X}"
            signals.append({
                "ECU": msg.name.split("_")[0] if "_" in msg.name else msg.name,
                "PID": msg_id,
                "SUB": sub,
                "SINAL": sig.name,
                "RAW_BYTES": " ".join([f"{b:02X}" for b in raw_bytes]),
                "VALOR": value
            })
        return signals

    except Exception as e:
        # Retorna informação de erro se a decodificação falhar
        return [{
            "ECU": hex(msg_id),
            "PID": msg_id,
            "SUB": "",
            "SINAL": "ERRO",
            "RAW_BYTES": " ".join([f"{b:02X}" for b in raw_bytes]),
            "VALOR": str(e)
        }]

def process_log_file(filepath):
    """
    Processa o arquivo de log linha por linha e decodifica as mensagens CAN.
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
    Salva os sinais decodificados em um arquivo de saída formatado.
    """
    with open(outpath, "w", encoding="utf-8") as f:
        f.write("ECU | PID | SUB | SINAL | RAW_BYTES | VALOR\n")
        f.write("-"*100 + "\n")
        for d in decoded:
            val = f"{d['VALOR']:.2f}" if isinstance(d['VALOR'], float) else str(d['VALOR'])
            f.write(
                f"{d['ECU']} | {d['PID']} | {d['SUB']} | {d['SINAL']} | {d['RAW_BYTES']} | {val}\n"
            )
            f.write("-"*100 + "\n")
    return outpath

if __name__ == "__main__":
    logfile = "canteste.log"          # Arquivo de log de entrada
    out = "decodedteste.txt"          # Arquivo de saída com os sinais decodificados
    decoded = process_log_file(logfile)
    save_decoded(decoded, out)
    print(f"Decodificação concluída. Resultado salvo em: {out}")
