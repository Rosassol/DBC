import cantools
import csv
import os

# CONFIGURAÇÕES 
DBC_FILE = "Model3CAN.dbc"
LOG_FILE = "1228ChargeDrive.txt"
OUTPUT_DIR = "output"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "decoded_can.csv")

os.makedirs(OUTPUT_DIR, exist_ok=True)

print("Carregando DBC...")
db = cantools.database.load_file(DBC_FILE, strict=False)
print("DBC carregado")

def hex_to_bytes(data_str):
    return bytes(int(b, 16) for b in data_str.split() if b)

def adjust_payload(data, expected_len):
    """
    Ajusta o payload para o tamanho esperado pelo DBC:
    - Completa com 0x00 se menor
    - Trunca se maior
    """
    if len(data) < expected_len:
        return data + bytes(expected_len - len(data))
    elif len(data) > expected_len:
        return data[:expected_len]
    return data

total_signals = 0

with open(LOG_FILE, newline="", encoding="utf-8", errors="ignore") as log, \
     open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as out:

    reader = csv.reader(log)
    writer = csv.writer(out, delimiter="|")

    writer.writerow([
        "ECU", "PID", "SUB", "SINAL", "RAW_BYTES", "VALOR"
    ])

    for line_num, row in enumerate(reader, start=1):
        try:
            # CAN ID 
          
            can_id_hex = row[5].strip().replace('"', '')

            if not can_id_hex.startswith("0x"):
                continue

            can_id_dec = int(can_id_hex, 16)

            # RAW BYTES
            # SEMPRE a última coluna
            raw_bytes = row[-1].replace('"', '').strip()

            data = hex_to_bytes(raw_bytes)

            # Ignora frames incompletos
            #if len(data) != 8:
                #continue
            
            # BUSCA MENSAGEM NO DBC
            message = db.get_message_by_frame_id(can_id_dec)

            # AJUSTE AUTOMÁTICO DO PAYLOAD
            expected_len = message.length
            data = adjust_payload(data, expected_len)

            # DECODIFICA 
            decoded = message.decode(data)

            for signal, value in decoded.items():
                writer.writerow([
                    message.name,     # ECU
                    can_id_hex,        # PID
                    "-",               # SUB (reservado)
                    signal,            # SINAL
                    raw_bytes,         # RAW_BYTES
                    value              # VALOR DECODIFICADO
                ])
                total_signals += 1

        except Exception as e:
            print(f"Erro na linha {line_num}: {e}")

print("Decodificação concluída")
print(f"Arquivo salvo em: {OUTPUT_FILE}")
print(f"Total de sinais decodificados: {total_signals}")