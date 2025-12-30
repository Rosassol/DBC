# 📡 Decodificador de Logs CAN usando DBC (Python)

Este projeto tem como objetivo **ler logs CAN brutos**, interpretar suas mensagens a partir de um **arquivo DBC** e **decodificar todos os sinais** para um formato legível, salvando o resultado em um arquivo CSV.

O script foi pensado para cenários reais (ex.: veículos elétricos como Tesla/BYD), lidando com **frames de tamanho variável**, erros no log e imperfeições comuns em DBCs reais.

---

## 🧠 Visão Geral

Fluxo geral do funcionamento:

1. Carrega o arquivo **DBC** (descrição das mensagens CAN)
2. Lê um arquivo de **log CAN** em formato texto/CSV
3. Extrai o **CAN ID** e os **bytes brutos** de cada frame
4. Ajusta automaticamente o tamanho do payload
5. Decodifica os sinais usando o `cantools`
6. Salva cada sinal decodificado em um arquivo `.csv`

---

## 📂 Estrutura do Projeto

```text
.
├── Model3CAN.dbc              # Arquivo DBC
├── 1228ChargeDrive.txt        # Log CAN bruto
├── decode_can.py              # Script principal
└── output/
    └── decoded_can.csv        # Arquivo CSV gerado
```

---

## ⚙️ Requisitos

* Python 3.8+
* Biblioteca `cantools`

Instalação da dependência:

```bash
pip install cantools
```

---

## 🔧 Configurações do Script

No início do código, é possível ajustar:

```python
DBC_FILE = "Model3CAN.dbc"          # Arquivo DBC
LOG_FILE = "1228ChargeDrive.txt"    # Log CAN de entrada
OUTPUT_DIR = "output"               # Pasta de saída
```

O arquivo de saída será gerado automaticamente como:

```text
output/decoded_can.csv
```

---

## 🧾 Formato do Arquivo de Saída (CSV)

O CSV gerado utiliza o caractere `|` como separador e possui as seguintes colunas:

| Coluna    | Descrição                   |
| --------- | --------------------------- |
| ECU       | Nome da mensagem CAN no DBC |
| PID       | CAN ID (hexadecimal)        |
| SUB       | Campo reservado             |
| SINAL     | Nome do sinal decodificado  |
| RAW_BYTES | Bytes CAN originais         |
| VALOR     | Valor físico decodificado   |

Cada **sinal** de uma mensagem gera **uma linha** no CSV.

---

## 🧩 Tratamento de Payload Variável

O script **não exige payload fixo de 8 bytes**.

Ele ajusta automaticamente o tamanho dos dados conforme definido no DBC:

* Se o payload for **menor**, completa com `0x00`
* Se for **maior**, trunca o excesso

Isso permite decodificar logs reais, onde frames incompletos são comuns.

---

## ⚠️ Tratamento de Erros

O script é tolerante a falhas:

* CAN IDs inexistentes no DBC são ignorados
* Linhas mal formatadas não interrompem a execução
* Erros são exibidos com o número da linha do log

Isso garante que o processamento continue mesmo com logs grandes e imperfeitos.

---

## ▶️ Como Executar

No terminal:

```bash
python3 decode_can.py
```

Ao final, será exibido:

* Caminho do arquivo gerado
* Quantidade total de sinais decodificados

---

## 📊 Exemplo de Saída

```text
VCFRONT|0x132|-|BatterySOC|89 E5 14 05|72.3
VCFRONT|0x132|-|BatteryVoltage|89 E5 14 05|356.1
```

---


## 🧑‍💻 Autor

Projeto desenvolvido para **análise e engenharia reversa de sinais CAN**, com foco em aplicações automotivas e veículos elétricos.

---

## 📜 Licença

Uso livre para fins educacionais e de pesquisa.
