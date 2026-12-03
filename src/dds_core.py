# -*- coding: utf-8 -*-
"""
DDS-01 — núcleo do algoritmo.
Compartilhado entre o banco de testes (notebook) e o embarcado (Raspberry Pi),
para garantir que os dois executem exatamente a mesma lógica.

    EAR      Soukupová & Čech (2016)
    PERCLOS  Wierwille et al. (1994); Dinges et al. (1998)
"""

import math, time, collections

# Os 6 pontos de cada olho no Face Mesh, na ordem do artigo do EAR:
# [canto 1, pálpebra sup. 1, pálpebra sup. 2, canto 2, pálpebra inf. 2, pálpebra inf. 1]
OLHO_ESQ = [362, 385, 387, 263, 373, 380]
OLHO_DIR = [33,  160, 158, 133, 153, 144]

# Limiares de PERCLOS por nível (seção 7.2 do TCC)
LIMIAR_N1, LIMIAR_N2, LIMIAR_N3 = 0.10, 0.15, 0.25
OLHO_FECHADO_S = 1.2        # fechamento contínuo que caracteriza microssono
AQUECIMENTO_S  = 10.0       # a janela precisa deste tempo antes de valer
PERMANENCIA_S  = 3.0        # tempo mínimo num nível antes de poder cair

NOMES = ["VIGILANCIA", "NIVEL 1", "NIVEL 2", "NIVEL 3"]


def ear(landmarks, indices, largura, altura):
    """Eye Aspect Ratio a partir de 6 landmarks normalizados do Face Mesh."""
    p = [(landmarks[i].x * largura, landmarks[i].y * altura) for i in indices]
    horizontal = math.dist(p[0], p[3])
    if horizontal < 1e-6:
        return 0.0
    return (math.dist(p[1], p[5]) + math.dist(p[2], p[4])) / (2.0 * horizontal)


def ear_medio(landmarks, largura, altura):
    """Média dos dois olhos — reduz o erro quando a cabeça está de perfil."""
    return (ear(landmarks, OLHO_ESQ, largura, altura) +
            ear(landmarks, OLHO_DIR, largura, altura)) / 2.0


class Detector:
    """Janela deslizante de PERCLOS + máquina de estados do alerta."""

    def __init__(self, limiar_ear=0.21, janela_s=60.0):
        self.limiar_ear = limiar_ear
        self.janela_s   = janela_s
        self.hist       = collections.deque()
        self.fechado_desde = None
        self.nivel      = 0
        self.nivel_desde = 0.0
        self.perclos    = 0.0
        self.aquecido   = False

    def zerar(self):
        self.hist.clear()
        self.fechado_desde = None
        self.nivel, self.perclos, self.aquecido = 0, 0.0, False

    def atualizar(self, valor_ear, agora=None):
        """Recebe o EAR do quadro (ou None se não há face). Devolve o nível 0–3."""
        agora = agora if agora is not None else time.time()

        if valor_ear is None:
            # sem face: o estado fica indeterminado, sem alerta
            self.fechado_desde = None
            self._mudar(0, agora)
            return self.nivel

        fechado = valor_ear < self.limiar_ear
        self.hist.append((agora, fechado))
        while self.hist and agora - self.hist[0][0] > self.janela_s:
            self.hist.popleft()

        self.perclos = sum(1 for _, f in self.hist if f) / len(self.hist)

        # a janela só vale depois de acumular histórico suficiente.
        # sem isso, o primeiro quadro com o olho fechado daria PERCLOS de 100%
        # e o dispositivo alarmaria no instante em que é ligado.
        span = agora - self.hist[0][0]
        self.aquecido = span >= min(AQUECIMENTO_S, self.janela_s * 0.5)

        self.fechado_desde = (self.fechado_desde or agora) if fechado else None
        longo = (self.fechado_desde is not None and
                 agora - self.fechado_desde >= OLHO_FECHADO_S)

        if longo:
            alvo = 3                      # microssono dispara mesmo sem janela aquecida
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
        """Sobe na hora; para descer, exige permanência mínima (evita oscilação)."""
        if alvo > self.nivel:
            self.nivel, self.nivel_desde = alvo, agora
        elif alvo < self.nivel and agora - self.nivel_desde >= PERMANENCIA_S:
            self.nivel, self.nivel_desde = alvo, agora
