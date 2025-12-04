import re
from pathlib import Path

# --- Mapeamento inicial dos sinais ---
# Dicionário que associa uma tupla (ECU, PID, SUB) a uma descrição e função para calcular o valor do sinal.
# ECU = identificador da unidade eletrônica
# PID = identificador do parâmetro
# SUB = subcódigo (pode ser "XX" para curinga)
# A função lambda recebe a lista de bytes e retorna o valor decodificado do sinal.
SIGNALS = {
    ("74B", "0562", "02"): ("Pedal do Freio", lambda b: b[4]),               # valor do pedal do freio no 5º byte (índice 4)
    ("74B", "0562", "01"): ("Pedal do Acelerador", lambda b: b[4]),          # pedal do acelerador no 5º byte
    ("789", "0462", "XX"): ("SoC", lambda b: b[4]),                          # estado de carga (State of Charge) na posição 5, subcódigo "XX" coringa
    ("789", "0762", "XX"): ("SoC - Actual", lambda b: ((b[2] * 256) + b[4]) / 100.0), # cálculo combinando bytes 3 e 5, dividido por 100
    ("38C", "01D5", "XX"): ("Tensão", lambda b: (b[0] + b[1]) * 0.008),      # tensão calculada pela soma dos dois primeiros bytes vezes 0.008
    ("7E8", "2111", "XX"): ("Temperatura", lambda b: b[6] - 40),             # temperatura no 7º byte subtraída de 40 (ajuste do valor)
}

# Regex para extrair a ECU e os 8 bytes hexadecimais da linha do log CAN.
# Exemplo de linha: "can0 74B [8] 00 56 2F 02 04 00 00 00"
LINE_RE = re.compile(r'can0\s+([0-9A-Fa-f]{3})\s+\[8\]\s+((?:[0-9A-Fa-f]{2}\s+){7}[0-9A-Fa-f]{2})')

# Função que converte lista de strings hexadecimais para inteiros
def hex_to_int_list(hex_list):
    return [int(h, 16) for h in hex_list]

# Função que extrai a ECU e os 8 bytes da linha, retornando None se não encontrar padrão esperado
def extract_ecu_pid_data(line):
    m = LINE_RE.search(line)  # tenta casar regex
    if not m:
        return None
    ecu = m.group(1).upper()  # código ECU (ex: "74B")
    raw_bytes = m.group(2).strip().split()  # lista dos 8 bytes em formato string (ex: ["00", "56", "2F", ...])
    return ecu, raw_bytes

# Função que decodifica uma linha do log: tenta extrair sinais conhecidos e calcular seus valores
def decode_message(line):
    res = extract_ecu_pid_data(line)
    if not res:
        return None  # linha não corresponde ao formato esperado
    ecu, raw_bytes = res
    if len(raw_bytes) < 8:
        return None  # garantia que tem 8 bytes completos

    data = hex_to_int_list(raw_bytes)  # converte bytes hex para inteiros
    pid = f"{data[0]:02X}{data[1]:02X}"  # PID é formado pelos 2 primeiros bytes concatenados em hex
    sub = f"{data[3]:02X}"                # subcódigo é o 4º byte (índice 3)
    key = (ecu, pid, sub)                 # chave exata
    key_xx = (ecu, pid, "XX")             # chave com curinga para subcódigo

    # verifica se chave exata ou chave com sub "XX" existe no mapeamento
    if key in SIGNALS:
        name, func = SIGNALS[key]
    elif key_xx in SIGNALS:
        name, func = SIGNALS[key_xx]
    else:
        return None  # sinal desconhecido

    try:
        value = func(data)  # calcula valor usando a função lambda associada
    except Exception as e:
        value = f"ERRO_CÁLCULO: {e}"  # captura erros no cálculo para debug

    # retorna um dicionário com os dados interpretados
    return {
        "ecu": ecu,
        "pid": pid,
        "sub": sub,
        "signal": name,
        "value": value,
        "raw": " ".join(raw_bytes)
    }

# Função para processar um arquivo de log inteiro, decodificando linha a linha
def process_log_file(filepath):
    decoded = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            d = decode_message(line.strip())
            if d:
                decoded.append(d)  # adiciona só as linhas decodificadas
    return decoded

# Função para salvar os dados decodificados em um arquivo de texto formatado
def save_decoded(decoded, outpath):
    with open(outpath, "w", encoding="utf-8") as f:
        f.write("ECU | PID | SUB | SINAL | RAW_BYTES | VALOR \n")
        f.write("-" * 80 + "\n")
        for d in decoded:
            val = d["value"]
            # formata valor com duas casas decimais se for float, senão converte para string direta
            val_str = f"{val:.2f}" if isinstance(val, float) else str(val)
            f.write(f"{d['ecu']} | {d['pid']} | {d['sub']} | {d['signal']} | {d['raw']} | {val_str}\n")
            #f.write("-" * 80 + "\n")
    return outpath

# --- Função de debug para ajudar a mapear sinais e ajustar o dicionário SIGNALS ---
# Mostra as primeiras linhas do log interpretadas com suposições parciais para ECU, PID e SUB.
def debug_log_file(filepath, limit=20):
    print("DEBUG: Mostrando primeiras linhas interpretadas\n")
    with open(filepath, "r", encoding="utf-8") as f:
        count = 0
        for line in f:
            res = extract_ecu_pid_data(line)
            if res:
                ecu, raw_bytes = res
                data = hex_to_int_list(raw_bytes)
                pid_guess = f"{data[0]:02X}{data[1]:02X}"  # tenta adivinhar PID
                sub_guess = f"{data[2]:02X}"               # tenta adivinhar sub (note que aqui é byte 3 e não 4)
                print(f"ECU={ecu} | PID={pid_guess} | SUB={sub_guess} | BYTES={raw_bytes}")
                count += 1
                if count >= limit:
                    break
    print("\nUse essas informações para ajustar o SIGNALS.\n")

# Bloco principal do programa, executa debug, processa arquivo e salva resultado
if __name__ == "__main__":
    logfile = "can.log"   # caminho para o arquivo de log CAN a ser processado
    out = "decoded_output.txt"  # arquivo onde o resultado será salvo

    # Etapa 1: mostrar preview para ajudar no mapeamento dos sinais
    debug_log_file(logfile, limit=20)

    # Etapa 2: processar todo o arquivo e salvar saída decodificada
    decoded = process_log_file(logfile)
    save_decoded(decoded, out)
    print(f"\nDecodificação concluída. Resultado salvo em: {out}")
