# DDS-01 — simulação no Wokwi (Raspberry Pi Pico + MicroPython)
#
# O Wokwi não simula o Raspberry Pi 3 nem câmera/MediaPipe. Esta simulação mostra:
#   - o MESMO circuito de sinalização (3 LEDs, buzzer, botão), em pinos do Pico;
#   - a MESMA lógica de alerta de src/dds_core.py (PERCLOS, níveis, aquecimento,
#     permanência, microssono), portada para MicroPython;
#   - o EAR vem de um potenciômetro deslizante no lugar da câmera:
#     deslizar para a esquerda = olho fechando.
#
# Pinos (Pi 3 real -> Pico na simulação; escolhidos para os fios não se cruzarem no diagrama):
#   J5  LED verde    BCM22 (pino 15) -> GP10
#   J7  LED amarelo  BCM23 (pino 16) -> GP11
#   J9  LED vermelho BCM24 (pino 18) -> GP12
#   J13 buzzer       BCM13 (pino 33) -> GP13  -> 1 kΩ -> base do BC338 (porta NOT Q1 no Wokwi);
#                    buzzer entre +5V (i26) e o coletor (j23); emissor (i25) no GND
#   J11 botão        BCM27 (pino 13) -> GP16
#   "EAR"            câmera + MediaPipe -> potenciômetro deslizante em GP28 (ADC2)
# Arquivos do projeto no Wokwi: main.py e diagram.json (só peças padrão do Wokwi)

from machine import Pin, PWM, ADC
import time

# ---- constantes iguais às de src/dds_core.py e src/ear_live.py
LIMIAR_EAR = 0.209            # calibrado no Pi em 19/10 (Rafael, de óculos)
LIMIAR_N1, LIMIAR_N2, LIMIAR_N3 = 0.10, 0.15, 0.25
OLHO_FECHADO_S = 1.2
AQUECIMENTO_S = 10.0
PERMANENCIA_S = 3.0
JANELA_S = 60.0
NOMES = ["VIGILANCIA", "NIVEL 1", "NIVEL 2", "NIVEL 3"]
TOM_HZ = 2000                 # um tom só, como no ear_live.py (frequência 0 = pausa)
BIPES = {1: [(TOM_HZ, 0.20)],
         2: [(TOM_HZ, 0.15), (0, 0.10), (TOM_HZ, 0.15), (0, 0.10), (TOM_HZ, 0.15)]}
TOM_CONTINUO = TOM_HZ
SILENCIO_S = 60
QUADRO_S = 0.1                # 10 quadros por segundo, como o Pi 3 com rosto


class Detector:
    """Janela deslizante de PERCLOS + máquina de estados (cópia de dds_core.Detector)."""

    def __init__(self, limiar_ear, janela_s):
        self.limiar_ear = limiar_ear
        self.janela_s = janela_s
        self.hist = []                # (t, fechado)
        self.fechado_desde = None
        self.nivel = 0
        self.nivel_desde = 0.0
        self.perclos = 0.0
        self.aquecido = False

    def atualizar(self, ear, agora):
        if ear is None:
            self.fechado_desde = None
            self._mudar(0, agora)
            return self.nivel
        fechado = ear < self.limiar_ear
        self.hist.append((agora, fechado))
        while self.hist and agora - self.hist[0][0] > self.janela_s:
            self.hist.pop(0)
        self.perclos = sum(1 for _, f in self.hist if f) / len(self.hist)
        self.aquecido = (agora - self.hist[0][0]) >= min(AQUECIMENTO_S, self.janela_s * 0.5)
        self.fechado_desde = (self.fechado_desde or agora) if fechado else None
        longo = self.fechado_desde is not None and agora - self.fechado_desde >= OLHO_FECHADO_S
        if longo:
            alvo = 3
        elif not self.aquecido:
            alvo = 0
        elif self.perclos >= LIMIAR_N3:
            alvo = 3
        elif self.perclos >= LIMIAR_N2:
            alvo = 2
        elif self.perclos >= LIMIAR_N1:
            alvo = 1
        else:
            alvo = 0
        self._mudar(alvo, agora)
        return self.nivel

    def _mudar(self, alvo, agora):
        if alvo > self.nivel:
            self.nivel, self.nivel_desde = alvo, agora
        elif alvo < self.nivel and agora - self.nivel_desde >= PERMANENCIA_S:
            self.nivel, self.nivel_desde = alvo, agora


# ---- hardware
led_ok, led_warn, led_alarm = Pin(10, Pin.OUT), Pin(11, Pin.OUT), Pin(12, Pin.OUT)
buzzer = PWM(Pin(13))                      # via 1 kΩ na base do NPN; o buzzer fica no coletor
buzzer.duty_u16(0)
botao = Pin(16, Pin.IN, Pin.PULL_UP)       # solto = 1, apertado = 0
pot = ADC(28)


def ler_ear():
    """Potenciômetro -> EAR entre 0,10 (fechado) e 0,40 (bem aberto).
    O pot está girado 180° no diagrama (o valor cresce para a esquerda); a leitura é invertida
    para que deslizar para a esquerda continue sendo olho fechando."""
    return 0.10 + 0.30 * (1 - pot.read_u16() / 65535)


def tom(freq):
    if freq:
        buzzer.freq(freq)
        buzzer.duty_u16(32768)
    else:
        buzzer.duty_u16(0)


# bipes sem travar o laço (no Pi isso é uma thread)
fila_bipes, fim_bipe = [], 0.0


def sinalizar(nivel):
    global fila_bipes, fim_bipe
    led_ok.value(1 if nivel == 0 else 0)
    led_warn.value(1 if nivel in (1, 2) else 0)
    led_alarm.value(1 if nivel == 3 else 0)
    fila_bipes, fim_bipe = list(BIPES.get(nivel, [])), 0.0
    tom(TOM_CONTINUO if nivel == 3 else 0)


def tocar_bipes(agora):
    global fim_bipe
    if fila_bipes and agora >= fim_bipe:
        f, dur = fila_bipes.pop(0)
        tom(f)
        fim_bipe = agora + dur
    elif not fila_bipes and fim_bipe and agora >= fim_bipe:
        tom(0)
        fim_bipe = 0.0


det = Detector(LIMIAR_EAR, JANELA_S)
t0 = time.ticks_ms()
silenciado_ate, nivel_ant, t_status = 0.0, -1, 0.0
print("DDS-01 (simulação). Deslize o potenciômetro para a esquerda = fechar o olho.")
print("Limiar EAR = %.3f | botão = reconhecer alerta (silencia %d s)" % (LIMIAR_EAR, SILENCIO_S))

while True:
    agora = time.ticks_diff(time.ticks_ms(), t0) / 1000.0
    ear = ler_ear()
    nivel = det.atualizar(ear, agora)

    if botao.value() == 0 and agora >= silenciado_ate:
        silenciado_ate = agora + SILENCIO_S
        print("[info] alerta reconhecido — silenciado por %d s" % SILENCIO_S)
    efetivo = 0 if agora < silenciado_ate else nivel
    if efetivo != nivel_ant:
        sinalizar(efetivo)
        nivel_ant = efetivo
    tocar_bipes(agora)

    if agora - t_status >= 0.5:
        t_status = agora
        aq = "" if det.aquecido else " (aquecendo)"
        fech = " OLHO FECHADO" if ear < LIMIAR_EAR else ""
        print("t=%5.1fs EAR %.3f%s | PERCLOS %5.1f%%%s | %s" %
              (agora, ear, fech, det.perclos * 100, aq, NOMES[efetivo]))

    time.sleep(QUADRO_S)
