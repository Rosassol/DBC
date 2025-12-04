import os
import re
import cantools

class UDSDecoder:
    def __init__(self, dbc_file):
        self.db = cantools.database.load_file(dbc_file, strict=False)
        # Mapeamento ECU_ID + PID + SUB -> DBC Message ID
        self.uds_to_dbc_mapping = {
            # ECU 7E8 (Temperaturas)
            ('7E8', '2111', '2F'): 2024,
            ('7E8', '2111', '30'): 2024,
            ('7E8', '2111', '31'): 2024,
            ('7E8', '2111', '3F'): 2024,
            ('7E8', '2111', '49'): 2024,
            # ECU 38C (Tensão)
            ('38C', '01D5', '03'): 908,
            # ECU 74B (Pedais)
            ('74B', '0562', '01'): 1875,
            ('74B', '0562', '02'): 1876,
            # ECU 789 (SOC)
            ('789', '0462', '05'): 1929,
            ('789', '0762', 'FD'): 1930,
        }

    def decode_message(self, raw_bytes, frame_id):
        try:
            payload = raw_bytes.ljust(8, b'\x00')
            decoded = self.db.decode_message(frame_id, payload)
            return decoded
        except Exception as e:
            print(f"Erro ao decodificar frame_id {frame_id}: {e}")
            return None

# Regex para linhas do log
LINE_RE = re.compile(r'\(\d+\.\d+\)\s+can0\s+([0-9A-Fa-f]+)\s+\[8\]\s+((?:[0-9A-Fa-f]{2}\s+){7}[0-9A-Fa-f]{2})')

def process_log_file(logfile, decoder):
    all_signals = []

    with open(logfile, "r", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            m = LINE_RE.search(line)
            if not m:
                continue

            ecu = m.group(1).upper()
            raw_bytes = bytes.fromhex(m.group(2))
            raw_str = " ".join(f"{b:02X}" for b in raw_bytes)

            # PID e SUB
            if len(raw_bytes) < 4:
                continue
            pid = f"{raw_bytes[0]:02X}{raw_bytes[1]:02X}"
            sub = f"{raw_bytes[3]:02X}"

            key = (ecu, pid, sub)
            if key not in decoder.uds_to_dbc_mapping:
                continue

            dbc_frame_id = decoder.uds_to_dbc_mapping[key]
            decoded = decoder.decode_message(raw_bytes, dbc_frame_id)
            if not decoded:
                continue

            # Seleciona apenas sinais que tenham valor no payload
            message = decoder.db.get_message_by_frame_id(dbc_frame_id)
            if not message:
                continue

            for sig in message.signals:
                # Verifica se o sinal existe no decodificado
                if sig.name in decoded:
                    value = decoded[sig.name]
                    if isinstance(value, float):
                        value = round(value, 2)

                    all_signals.append({
                        "ECU": ecu,
                        "PID": pid,
                        "SUB": sub,
                        "SINAL": sig.name,
                        "RAW_BYTES": raw_str,
                        "VALOR": value
                    })
                    # Para temperaturas, pegamos apenas o sinal relevante por mensagem
                    break

    return all_signals

def save_decoded(decoded, outpath):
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
    logfile = "canteste.log"
    out_dir = "out"
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "decodedteste_final1.txt")

    decoder = UDSDecoder("byd.dbc")
    decoded = process_log_file(logfile, decoder)
    save_decoded(decoded, out_file)
    print(f"✅ Decodificação concluída. Resultado salvo em: {out_file}")
