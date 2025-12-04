# 🚗🔧 Decodificação de Logs CAN com DBC

Este projeto tem como objetivo **decodificar logs de mensagens CAN** utilizando um **arquivo DBC** que descreve os sinais.  

A partir de um log no formato:  

```
(1749229096.601864) can0 74B [8] 05 62 01 01 63 00 AA AA
```

O programa identifica o **ID da mensagem**, extrai os **8 bytes** de payload e, usando o **DBC**, traduz esses bytes em **valores físicos** (ex.: temperatura, tensão, SOC, pedal do acelerador, freio etc.).  

O resultado é salvo em um arquivo `.txt` organizado e fácil de ler.

---

## 📂 Estrutura do Projeto

├── byd.dbc # Arquivo DBC com a descrição das mensagens \
├── canteste.log # Arquivo de log CAN bruto\
├── decodedteste.txt # Saída gerada após a decodificação\
└── decoder_dbc.py # Script principal (código Python)

---

## ⚙️ Pré-requisitos

- **Python 3.8+**
- Pip instalado

---

## 🚀 Como rodar o projeto

### 1. Clone este repositório
```bash
git clone https://github.com/Rosassol/exer_decoder.git
cd DBC
```
---
### 2. Crie e ative o ambiente virtual

No Linux/Mac:
```
python3 -m venv .venv
source .venv/bin/activate
```

No Windows (PowerShell):
```
python -m venv .venv
venv\Scripts\Activate
```

### 3. Instale as dependências
```
pip install -r requirements.txt
```
### 4. Execute o decoder
```
python decoder_dbc.py
```
#### Dica: você pode alterar os arquivos de log e de saída no decoder_dbc.py:
```
logfile = "canteste.log"
out = "decodedteste.txt"
```
## 📖 Exemplo de saída (decodedteste.txt)

```
ECU | PID  | SUB | SINAL         | RAW_BYTES                  | VALOR
--------------------------------------------------------------------------------
ECU_7E8 | 07E8 | 06 | Temperatura     | 05 62 01 01 63 00 AA AA | 27
--------------------------------------------------------------------------------
ECU_74B | 074B | 02 | PedalFreio | 05 62 01 02 55 00 AA AA | 85
--------------------------------------------------------------------------------
ECU_74B | 0562 | 01 | Pedal do Acelerador | 05 62 01 01 63 00 AA AA | 99
--------------------------------------------------------------------------------
```
## ✨ Legenda:

ECU → Unidade de controle que envia a mensagem

PID → ID da mensagem em hexadecimal

SUB → Byte onde o sinal começa

SINAL → Nome do sinal (definido no DBC)

RAW_BYTES → Payload original da mensagem (em hex)

VALOR → Valor físico traduzido pelo DBC

---
## 🛠️ Personalização

Para usar outro arquivo de log, edite no decoder_dbc.py:
```
logfile = "seu_arquivo.log"
out = "resultado.txt"
```
- Para adicionar novos sinais ou mensagens, edite o arquivo byd.dbc.
O script automaticamente tentará decodificar o que estiver no DBC.

## ⚠️ Observações

- O DBC atual (byd.dbc) contém definições para sinais como Temperatura, Tensão, SOC, Pedal do Acelerador e Freio.

- Caso novas mensagens CAN sejam descobertas, basta adicioná-las ao byd.dbc.

- Se uma mensagem não for encontrada no DBC, o programa marca como ERRO, mas ainda mostra os bytes crus.


---
Projeto desenvolvido para engenharia reversa de mensagens CAN em veículos elétricos, utilizando Python + Cantools.
