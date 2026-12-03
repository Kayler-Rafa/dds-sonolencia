# DDS-01 — detector de sonolência em Raspberry Pi

Protótipo de TCC: um detector de sonolência para motoristas que roda num **Raspberry Pi 3 Model B** com câmera NoIR (OV5647). A partir do rosto, ele calcula o **EAR** (Eye Aspect Ratio, Soukupová & Čech, 2016) e o **PERCLOS** (porcentagem do tempo com o olho fechado numa janela de 60 s) e aciona LEDs e um buzzer em quatro níveis de alerta.

## Como funciona

- O MediaPipe Face Mesh dá os pontos do rosto. Com 6 pontos de cada olho, calcula-se o EAR e usa-se a média dos dois olhos.
- Olho **fechado** quando EAR < limiar. O limiar é calibrado por pessoa: 0,75 × mediana do EAR com os olhos abertos durante 30 s.
- **Níveis** (`src/dds_core.py`):

| Nível | Quando |
|---|---|
| 0 — vigilância | PERCLOS < 10 % |
| 1 | PERCLOS ≥ 10 % |
| 2 | PERCLOS ≥ 15 % |
| 3 | PERCLOS ≥ 25 % **ou** olho fechado sem interrupção por ≥ 1,2 s (microssono) |

- **Aquecimento:** nos primeiros 10 s a janela ainda não vale, e só o microssono dispara. Isso evita alarme falso ao ligar.
- **Permanência:** para baixar de nível, é preciso ficar 3 s no nível atual. Isso evita oscilação.
- **Uma só implementação:** toda a lógica fica em `src/dds_core.py`. O banco de testes no notebook e a versão do Pi usam o mesmo código, então o que se mede no notebook vale para o Pi.

## Estrutura

```
src/
  dds_core.py        algoritmo (EAR, PERCLOS, máquina de estados) — a única fonte da lógica
  ear_live.py        versão embarcada: picamera2 + GPIO (LEDs, buzzer, botão), log CSV por sessão
  teste_ear.py       banco de testes no notebook (webcam ou vídeo, com HUD)
  requirements.txt
tools/
  teste_gpio.py      teste guiado do circuito (LEDs, buzzer, botão)
  analisar_log.py    resumo de um log do ear_live.py (taxa de quadros, latência, níveis, temperatura)
  validar_pi.sh, teste_fonte.sh, foto_evidencia.py, simular_integracao.py, ouvir_niveis.py
  tcc_check/         coleta e análise das sessões de validação (matriz de confusão, latência, alertas)
  pcb/               placa (KiCad, Gerber, versão para placa perfurada)
  wokwi/             simulação do circuito no Wokwi
dados_exemplo/       sessões de validação reais de 03/12/2026 (ver abaixo)
requirements.txt
```

## Instalação

**Notebook (Windows/Linux), banco de testes com webcam:**

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python src/teste_ear.py
```

**Raspberry Pi:**

1. **Sistema:** Raspberry Pi OS **64-bit** (`uname -m` deve dar `aarch64`). O MediaPipe não existe para 32-bit.
2. **picamera2:** vem do apt, não do pip.
   ```bash
   sudo apt install -y python3-picamera2 python3-libcamera python3-venv
   ```
3. **Ambiente:** o venv precisa enxergar os pacotes do sistema.
   ```bash
   python3 -m venv --system-site-packages ~/dds-venv
   source ~/dds-venv/bin/activate
   ```
4. **Dependências:**
   ```bash
   pip install -r requirements.txt
   ```
5. **Rodar:**
   ```bash
   python src/ear_live.py --calibrar     # 30 s olhando para a câmera
   python src/ear_live.py --headless     # sem janela, por SSH
   ```

Cuidados com as versões:
- **mediapipe:** use exatamente a **0.10.18**. Acima dela não há pacote ARM64 e o `mp.solutions` foi removido.
- **opencv-python:** **não** instale. O mediapipe já traz o `opencv-contrib-python`, e o `opencv-python` novo exige `numpy>=2`, que quebra o mediapipe.

## Ligações (numeração BCM)

| Componente | GPIO | Pino físico |
|---|---|---|
| LED verde (nível 0) | 22 | 15 |
| LED amarelo (níveis 1–2) | 23 | 16 |
| LED vermelho (nível 3) | 24 | 18 |
| Buzzer passivo (PWM, via transistor NPN; 1 kΩ na base) | 13 | 33 |
| Botão (silencia por 60 s, pull-up interno, para o GND) | 27 | 13 |

Cada LED tem um resistor de 330 Ω em série.

## Dados de exemplo

`dados_exemplo/` tem as quatro sessões de validação gravadas no Pi em 03/12/2026, com luz natural, sem óculos, IR desligado e limiar 0,1710:

| Sessão | O que é |
|---|---|
| S1 | 10 min de olhos abertos (linha de base) |
| S4 | 10 min de uso normal, com um olhar ao retrovisor por minuto |
| S5 | 10 fechamentos de 2 s (microssono simulado) |
| S5b | 10 piscadas longas de 0,8 s (controle) |

Cada sessão tem três arquivos:
- `*_quadros.csv`: uma linha por quadro, com `timestamp, ear, fechado, perclos, nivel, face, lat_ms, temp_cpu`.
- `*_marcas.csv`: instantes dos bipes do roteiro (`fecha`/`abre`/`olhar`).
- `*_info.txt`: condições da sessão.

Também há dois relatórios da análise:
- `relatorio.txt`: atraso de reação de 0,3 s.
- `relatorio_atraso_medido_1.13.txt`: atraso medido nos próprios dados.

Para refazer a análise:

```bash
python tools/tcc_check/analisar_validacao.py dados_exemplo/ --atraso-reacao 0.3
```

As marcas são o instante em que o bipe foi emitido no Pi. O olho fechou, em mediana, 1,13 s depois. Esse intervalo inclui o atraso do som no terminal e o tempo de reação, e é por isso que a análise tem a opção `--atraso-reacao`.
